"""Opt-in Matter.js provisioning and child-process ownership for PAFPlayer.

No download, listener, or background thread is created on import or while disabled.
The Matter child talks to its owning player through inherited pipes, never a shell.
"""
from __future__ import annotations
from collections import deque
from datetime import datetime
from pathlib import Path
import contextlib
import hashlib
import json
import math
import os
import platform
import queue
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

NODE_VERSION = '22.23.5'
MATTER_VERSION = '0.18.1'
ASSETS = {'bridge.js': "// Optional Matter.js bridge. The parent player owns command validation and execution.\n// Pairing information travels only over the private parent/child pipe.\nimport fs from 'node:fs';\nimport path from 'node:path';\nimport { createRequire } from 'node:module';\nimport { createInterface } from 'node:readline';\nimport { createHash } from 'node:crypto';\n\nconst runtime = process.env.PAF_MATTER_RUNTIME;\nconst privateDir = process.env.PAF_MATTER_PRIVATE;\nif (!runtime || !privateDir || path.basename(privateDir) !== 'private') throw Error('Private Matter paths required');\nfs.mkdirSync(privateDir, { recursive: true });\nconst require = createRequire(path.join(runtime, 'package.json'));\n// Configure the library BEFORE importing its platform bootstrap. Never use its home-directory defaults.\nconst { config } = require('@matter/nodejs/config');\nconfig.defaultStoragePath = path.join(privateDir, 'storage');\nconfig.loadConfigFile = false;\nconfig.loadProcessArgv = false;\nconfig.loadProcessEnv = false;\nconfig.trapProcessSignals = false;\nconfig.trapUnhandledErrors = false;\nconst { Endpoint, ServerNode, VendorId, Logger } = require('@matter/main');\nconst { BridgedDeviceBasicInformationServer } = require('@matter/main/behaviors/bridged-device-basic-information');\nconst { OnOffPlugInUnitDevice, OnOffPlugInUnitRequirements } = require('@matter/main/devices/on-off-plug-in-unit');\nconst { DimmablePlugInUnitDevice, DimmablePlugInUnitRequirements } = require('@matter/main/devices/dimmable-plug-in-unit');\nconst { SpeakerDevice, SpeakerRequirements } = require('@matter/main/devices/speaker');\nconst { AggregatorEndpoint } = require('@matter/main/endpoints/aggregator');\n// Library logs include credentials during startup; use only the structured messages below.\nLogger.level = 'fatal';\nLogger.log = () => {};\n\nconst send = value => process.stdout.write(JSON.stringify(value) + '\\n');\nconst pending = new Map();\nlet sequence = 0, server, closing = false, lastParent = Date.now();\nfunction execute(id, command, value) {\n    const request = ++sequence;\n    return new Promise((resolve, reject) => {\n        const timer = setTimeout(() => { pending.delete(request); reject(Error('Player did not acknowledge command')); }, 4000);\n        pending.set(request, { resolve, reject, timer });\n        send({ event: 'command', request, id, command, value });\n    });\n}\n\n// Override controller command handlers, not state-change observers. Status synchronization\n// and resetting a momentary endpoint therefore cannot execute a player command again.\nfunction switchBehavior(definition) {\n    const Base = definition.device === 'speaker' ? SpeakerRequirements.OnOffServer : OnOffPlugInUnitRequirements.OnOffServer;\n    return class PlayerSwitch extends Base {\n        async on() {\n            await execute(definition.id, definition.on, true);\n            this.state.onOff = definition.kind !== 'momentary';\n        }\n        async off() {\n            if (definition.kind !== 'momentary') await execute(definition.id, definition.off, false);\n            this.state.onOff = false;\n        }\n        async toggle() {\n            if (definition.kind === 'momentary' || !this.state.onOff) await this.on();\n            else await this.off();\n        }\n    };\n}\nfunction levelBehavior(definition) {\n    const Base = definition.device === 'speaker' ? SpeakerRequirements.LevelControlServer : DimmablePlugInUnitRequirements.LevelControlServer;\n    return class PlayerLevel extends Base {\n        async moveToLevelLogic(level) {\n            const percent = Math.round(Math.max(0, Math.min(254, level)) / 254 * 100);\n            await execute(definition.id, definition.command, percent);\n            this.state.currentLevel = Math.max(1, level);\n        }\n    };\n}\n\nconst endpoints = new Map();\nlet definitions = [];\nasync function createNode(settings) {\n    definitions = settings.commands.endpoints;\n    server = await ServerNode.create({\n        id: 'pafplayer',\n        network: { port: settings.port },\n        commissioning: { passcode: settings.passcode, discriminator: settings.discriminator },\n        productDescription: { name: 'PAFPlayer experimental bridge', deviceType: AggregatorEndpoint.deviceType },\n        basicInformation: {\n            vendorName: 'PAFPlayer', vendorId: VendorId(0xfff1), productId: 0x8000,\n            nodeLabel: 'PAFPlayer', productName: 'PAFPlayer experimental bridge',\n            serialNumber: settings.identity, uniqueId: settings.identity,\n        },\n    });\n    server.lifecycle.commissioned.on(() => send({event:'status',commissioned:true}));\n    server.lifecycle.decommissioned.on(() => send({event:'status',commissioned:false}));\n    const aggregator = new Endpoint(AggregatorEndpoint, { id: 'commands' });\n    await server.add(aggregator);\n    for (const definition of definitions) {\n        const Switch = switchBehavior(definition);\n        const Level = definition.kind === 'level' ? levelBehavior(definition) : null;\n        let type = OnOffPlugInUnitDevice.with(Switch, BridgedDeviceBasicInformationServer);\n        if (definition.kind === 'level') type = (definition.device === 'speaker' ? SpeakerDevice : DimmablePlugInUnitDevice).with(Switch, Level, BridgedDeviceBasicInformationServer);\n        const endpoint = new Endpoint(type, {\n            id: definition.id,\n            bridgedDeviceBasicInformation: { nodeLabel: definition.name, productName: definition.name,\n                uniqueId: createHash('sha256').update(settings.identity + '-' + definition.id).digest('hex').slice(0,32), reachable: true },\n            onOff: { onOff: false },\n            ...(definition.kind === 'level' ? { levelControl: { currentLevel: 1 } } : {}),\n        });\n        await aggregator.add(endpoint);\n        endpoints.set(definition.id, { endpoint, Switch, Level });\n    }\n    if (!settings.offline) await server.start();\n    const codes = server.state.commissioning.pairingCodes;\n    send({ event: 'ready', commissioned: server.lifecycle.isCommissioned,\n        manual: codes.manualPairingCode, qr: codes.qrPairingCode,\n        endpoints: definitions.length, rss: process.memoryUsage().rss });\n}\n\nasync function synchronize(values) {\n    for (const definition of definitions) {\n        if (!definition.state || !(definition.state in values)) continue;\n        const { endpoint } = endpoints.get(definition.id);\n        const value = values[definition.state];\n        const onOff = definition.kind === 'level' ? Number(value) > 0 : Boolean(value);\n        const update = { onOff: { onOff } };\n        if (definition.kind === 'level') update.levelControl = { currentLevel: Math.max(1, Math.min(254, Math.round(Number(value) * 254 / 100))) };\n        await endpoint.set(update);\n    }\n}\n\nasync function close() {\n    if (closing) return;\n    closing = true;\n    for (const request of pending.values()) { clearTimeout(request.timer); request.reject(Error('Bridge stopping')); }\n    pending.clear();\n    try { if (server) await server.close(); } finally { process.exit(0); }\n}\nconst input = createInterface({ input: process.stdin, crlfDelay: Infinity });\nlet chain = Promise.resolve();\ninput.on('line', line => {\n    if (line.length > 65536) return;\n    let message;\n    try { message = JSON.parse(line); } catch { return; }\n    lastParent = Date.now();\n    // Acknowledgements must bypass the serialized operation queue to avoid deadlock.\n    if (message.type === 'result') {\n        const request = pending.get(message.request);\n        if (request) { clearTimeout(request.timer); pending.delete(message.request); message.ok ? request.resolve() : request.reject(Error('Player rejected command')); }\n        return;\n    }\n    if (message.type === 'stop') { close(); return; }\n    chain = chain.then(async () => {\n        if (message.type === 'init') await createNode(message);\n        else if (message.type === 'state' && server) await synchronize(message.values);\n        else if (message.type === 'commission' && server) {\n            await server.act(agent => agent.commissioning.enterCommissionableMode());\n            send({ event: 'pairing', commissioned: server.lifecycle.isCommissioned, ...{\n                manual: server.state.commissioning.pairingCodes.manualPairingCode,\n                qr: server.state.commissioning.pairingCodes.qrPairingCode } });\n        } else if (message.type === 'probe' && process.env.PAF_MATTER_TEST === '1') {\n            const item = endpoints.get(message.id);\n            await item.endpoint.act(agent => agent.get(item.Switch).on());\n            send({ event: 'probe-done', on: item.endpoint.state.onOff.onOff });\n        } else if (message.type === 'probe-level' && process.env.PAF_MATTER_TEST === '1') {\n            const item = endpoints.get(message.id);\n            await item.endpoint.act(agent => agent.get(item.Level).moveToLevelWithOnOff({level:message.value,transitionTime:0,optionsMask:0,optionsOverride:0}));\n            send({ event: 'probe-level-done', level:item.endpoint.state.levelControl.currentLevel });\n        }\n    }).catch(() => {\n        send({ event: 'error', message: 'Matter operation failed. Check IPv6, port availability, and local network access.' });\n        if (message.type === 'init') close();\n    });\n});\ninput.on('close', close);\nprocess.on('SIGTERM', close);\nprocess.on('SIGINT', close);\nsetInterval(() => { if (Date.now() - lastParent > 20000) close(); }, 5000).unref();\nsend({ event: 'loaded' });\n", 'commands.json': '{\n  "schema": 1,\n  "external_commands_enabled": false,\n  "endpoints": [\n    {"id":"playback","name":"PAF Playback","kind":"switch","on":"play","off":"pause","state":"playing"},\n    {"id":"volume","name":"PAF Volume","kind":"level","device":"speaker","command":"volume","on":"unmute","off":"mute","state":"volume"},\n    {"id":"next","name":"PAF Next","kind":"momentary","on":"next"},\n    {"id":"previous","name":"PAF Previous","kind":"momentary","on":"previous"},\n    {"id":"stop","name":"PAF Stop","kind":"momentary","on":"stop"},\n    {"id":"toggle","name":"PAF Toggle","kind":"momentary","on":"toggle"},\n    {"id":"shuffle","name":"PAF Shuffle","kind":"switch","on":"shuffle_on","off":"shuffle_off","state":"shuffle"},\n    {"id":"mute","name":"PAF Mute","kind":"switch","on":"mute","off":"unmute","state":"muted"},\n    {"id":"louder","name":"PAF Louder","kind":"momentary","on":"volume_up"},\n    {"id":"quieter","name":"PAF Quieter","kind":"momentary","on":"volume_down"},\n    {"id":"favorite","name":"PAF Favorite","kind":"switch","on":"favorite_on","off":"favorite_off","state":"favorite"},\n    {"id":"rating","name":"PAF Rating","kind":"level","command":"rating","on":"rating_full","off":"rating_clear","state":"rating"}\n  ],\n  "external_commands": {}\n}\n', 'package.json': '{\n  "name": "pafplayer-matter",\n  "version": "1.0.0",\n  "private": true,\n  "type": "module",\n  "description": "Optional experimental Matter endpoints for PAFPlayer",\n  "license": "UNLICENSED",\n  "engines": { "node": ">=22.13.0 <23" },\n  "dependencies": { "@matter/main": "0.18.1" }\n}\n', 'package-lock.json': '{\n  "name": "pafplayer-matter",\n  "version": "1.0.0",\n  "lockfileVersion": 3,\n  "requires": true,\n  "packages": {\n    "": {\n      "name": "pafplayer-matter",\n      "version": "1.0.0",\n      "license": "UNLICENSED",\n      "dependencies": {\n        "@matter/main": "0.18.1"\n      },\n      "engines": {\n        "node": ">=22.13.0 <23"\n      }\n    },\n    "node_modules/@matter/general": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/general/-/general-0.18.1.tgz",\n      "integrity": "sha512-8ysTisYf4t3H0FkyRjIZSzVU+wqBDkvG6xAEp1cbhbmaMNRfZC89eu2R8ssKBJE5JSglzz/i3TOt4Wc/83zjLg==",\n      "license": "Apache-2.0",\n      "dependencies": {\n        "@noble/curves": "^2.4.0",\n        "@noble/hashes": "^2.4.0",\n        "@noble/post-quantum": "^0.7.1"\n      }\n    },\n    "node_modules/@matter/main": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/main/-/main-0.18.1.tgz",\n      "integrity": "sha512-dzRvPy+h6Dl7enJRI60M7YUNxu1pkh5s0n5nr9qhk6rbs0B/9FoD9IEGxuQZ5J53hS4VgJiZy8ZBrHJW91kkmg==",\n      "license": "Apache-2.0",\n      "dependencies": {\n        "@matter/general": "0.18.1",\n        "@matter/model": "0.18.1",\n        "@matter/node": "0.18.1",\n        "@matter/protocol": "0.18.1",\n        "@matter/types": "0.18.1"\n      },\n      "optionalDependencies": {\n        "@matter/nodejs": "0.18.1"\n      }\n    },\n    "node_modules/@matter/model": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/model/-/model-0.18.1.tgz",\n      "integrity": "sha512-ovUCAoM06qQatONeSJm/ZeGv/qlqOfvtcgrPk1afnLRiEGNewyn9yY/x6bAM0RCbPmAk9uH4GwUR8lMi02Tvpw==",\n      "license": "Apache-2.0",\n      "dependencies": {\n        "@matter/general": "0.18.1"\n      }\n    },\n    "node_modules/@matter/node": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/node/-/node-0.18.1.tgz",\n      "integrity": "sha512-SCgt2ARIrKUQruyf2yz70J1Un/QvpqL1/GfkM8tiZ1Zv+R5vdS4GJz3PcqZI/GZ8A1isniQwUYvMhIuoKP5HAg==",\n      "license": "Apache-2.0",\n      "dependencies": {\n        "@matter/general": "0.18.1",\n        "@matter/model": "0.18.1",\n        "@matter/protocol": "0.18.1",\n        "@matter/types": "0.18.1"\n      }\n    },\n    "node_modules/@matter/nodejs": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/nodejs/-/nodejs-0.18.1.tgz",\n      "integrity": "sha512-7pdSxFjoAPux/uB7P0dGLP7lQpsoEMwIidyiZZ8hr361D90HxPab9fUufpNoMQam3PY8oKIP7HmzG1dI+YOfnQ==",\n      "license": "Apache-2.0",\n      "optional": true,\n      "dependencies": {\n        "@matter/general": "0.18.1",\n        "@matter/node": "0.18.1",\n        "@matter/protocol": "0.18.1",\n        "@matter/types": "0.18.1"\n      },\n      "engines": {\n        "node": ">=20.19.0 <21.0.0 || >=22.13.0"\n      }\n    },\n    "node_modules/@matter/protocol": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/protocol/-/protocol-0.18.1.tgz",\n      "integrity": "sha512-LT/49Y5yVGRIWTVDMUvIZRBUyi5cTHIJTvzh0A1x8lrCtyE93pyCl/dssWfM+qgk5443vl1ZqnPZJZ6z2L6OAA==",\n      "license": "Apache-2.0",\n      "dependencies": {\n        "@matter/general": "0.18.1",\n        "@matter/model": "0.18.1",\n        "@matter/types": "0.18.1"\n      }\n    },\n    "node_modules/@matter/types": {\n      "version": "0.18.1",\n      "resolved": "https://registry.npmjs.org/@matter/types/-/types-0.18.1.tgz",\n      "integrity": "sha512-9xBXt3iospSGLEWRlWqFsxw7N+dey57tLHdkE+ydq9UdxBKIIOuCJk6FcFBBvqTcTBDCyZ3DJrSa5Zh2ArSZJQ==",\n      "license": "Apache-2.0",\n      "dependencies": {\n        "@matter/general": "0.18.1",\n        "@matter/model": "0.18.1"\n      }\n    },\n    "node_modules/@noble/ciphers": {\n      "version": "2.4.0",\n      "resolved": "https://registry.npmjs.org/@noble/ciphers/-/ciphers-2.4.0.tgz",\n      "integrity": "sha512-AnjFn0Jv92laAkvMrghlFZq4qQCIN/4DxFV/eooqtC2YTjB7kBeLMS2T9KJX4Dn+ZVXLOwK0lSgqDtx9gvxtiw==",\n      "license": "MIT",\n      "engines": {\n        "node": ">= 20.19.0"\n      },\n      "funding": {\n        "url": "https://paulmillr.com/funding/"\n      }\n    },\n    "node_modules/@noble/curves": {\n      "version": "2.4.0",\n      "resolved": "https://registry.npmjs.org/@noble/curves/-/curves-2.4.0.tgz",\n      "integrity": "sha512-P4/62zrgfH33CneE3Dn4WhJVA22YUU0eR51wKIan4NVRvwsA0YnPTwWGpNbpuacSujmSFLvyzpyuR30+fbq2Ew==",\n      "license": "MIT",\n      "dependencies": {\n        "@noble/hashes": "2.4.0"\n      },\n      "engines": {\n        "node": ">= 20.19.0"\n      },\n      "funding": {\n        "url": "https://paulmillr.com/funding/"\n      }\n    },\n    "node_modules/@noble/hashes": {\n      "version": "2.4.0",\n      "resolved": "https://registry.npmjs.org/@noble/hashes/-/hashes-2.4.0.tgz",\n      "integrity": "sha512-X5XaVWZIBCT7HHZGm5I7ZQXDwLG+bGXuSrMQAW+7Zvl87h1kmc1ZB1VSRJcpUfoUrGQp4Fkoxm5kZ+Ms+aW+eA==",\n      "license": "MIT",\n      "engines": {\n        "node": ">= 20.19.0"\n      },\n      "funding": {\n        "url": "https://paulmillr.com/funding/"\n      }\n    },\n    "node_modules/@noble/post-quantum": {\n      "version": "0.7.1",\n      "resolved": "https://registry.npmjs.org/@noble/post-quantum/-/post-quantum-0.7.1.tgz",\n      "integrity": "sha512-+P9981IiAnVh+rmcubozzVwrEy3XsN/tMhTnvsjV9VDaYpOnNCqWqKo2FLWxbu92YHfjGIlE5XnW175UK+ln+Q==",\n      "license": "MIT",\n      "dependencies": {\n        "@noble/ciphers": "2.4.0",\n        "@noble/curves": "2.4.0",\n        "@noble/hashes": "2.4.0"\n      },\n      "engines": {\n        "node": ">= 20.19.0"\n      },\n      "funding": {\n        "url": "https://paulmillr.com/funding/"\n      }\n    }\n  }\n}\n', 'install-matter.bat': '@echo off\nsetlocal\nset "PAF_ROOT=%~dp0..\\..\\"\necho %ansi_color_less_important%%star2% Installing PAFPlayer Matter support%ansi_color_normal%\ncall "%PAF_ROOT%PAFPlayer.bat" --matter install\nexit /b %errorlevel%\n', 'start-matter.bat': '@echo off\nsetlocal\nset "PAF_ROOT=%~dp0..\\..\\"\necho %ansi_color_less_important%%star2% Enabling PAFPlayer Matter support%ansi_color_normal%\ncall "%PAF_ROOT%PAFPlayer.bat" --matter enable\nexit /b %errorlevel%\n', 'stop-matter.bat': '@echo off\nsetlocal\nset "PAF_ROOT=%~dp0..\\..\\"\necho %ansi_color_less_important%%star2% Disabling PAFPlayer Matter support%ansi_color_normal%\ncall "%PAF_ROOT%PAFPlayer.bat" --matter disable\nexit /b %errorlevel%\n', 'THIRD-PARTY-NOTICES.txt': 'PAFPlayer optional Matter integration — third-party notices\nMatter.js 0.18.1 is used directly; PAFPlayer is not Matter-certified.\nNode.js 22.23.5 is downloaded separately from nodejs.org. Its complete LICENSE file is retained beside node.exe.\n\n@matter/general 0.18.1 — Apache-2.0\n                                 Apache License\n                           Version 2.0, January 2004\n                        http://www.apache.org/licenses/\n\n   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION\n\n   1. Definitions.\n\n      "License" shall mean the terms and conditions for use, reproduction,\n      and distribution as defined by Sections 1 through 9 of this document.\n\n      "Licensor" shall mean the copyright owner or entity authorized by\n      the copyright owner that is granting the License.\n\n      "Legal Entity" shall mean the union of the acting entity and all\n      other entities that control, are controlled by, or are under common\n      control with that entity. For the purposes of this definition,\n      "control" means (i) the power, direct or indirect, to cause the\n      direction or management of such entity, whether by contract or\n      otherwise, or (ii) ownership of fifty percent (50%) or more of the\n      outstanding shares, or (iii) beneficial ownership of such entity.\n\n      "You" (or "Your") shall mean an individual or Legal Entity\n      exercising permissions granted by this License.\n\n      "Source" form shall mean the preferred form for making modifications,\n      including but not limited to software source code, documentation\n      source, and configuration files.\n\n      "Object" form shall mean any form resulting from mechanical\n      transformation or translation of a Source form, including but\n      not limited to compiled object code, generated documentation,\n      and conversions to other media types.\n\n      "Work" shall mean the work of authorship, whether in Source or\n      Object form, made available under the License, as indicated by a\n      copyright notice that is included in or attached to the work\n      (an example is provided in the Appendix below).\n\n      "Derivative Works" shall mean any work, whether in Source or Object\n      form, that is based on (or derived from) the Work and for which the\n      editorial revisions, annotations, elaborations, or other modifications\n      represent, as a whole, an original work of authorship. For the purposes\n      of this License, Derivative Works shall not include works that remain\n      separable from, or merely link (or bind by name) to the interfaces of,\n      the Work and Derivative Works thereof.\n\n      "Contribution" shall mean any work of authorship, including\n      the original version of the Work and any modifications or additions\n      to that Work or Derivative Works thereof, that is intentionally\n      submitted to Licensor for inclusion in the Work by the copyright owner\n      or by an individual or Legal Entity authorized to submit on behalf of\n      the copyright owner. For the purposes of this definition, "submitted"\n      means any form of electronic, verbal, or written communication sent\n      to the Licensor or its representatives, including but not limited to\n      communication on electronic mailing lists, source code control systems,\n      and issue tracking systems that are managed by, or on behalf of, the\n      Licensor for the purpose of discussing and improving the Work, but\n      excluding communication that is conspicuously marked or otherwise\n      designated in writing by the copyright owner as "Not a Contribution."\n\n      "Contributor" shall mean Licensor and any individual or Legal Entity\n      on behalf of whom a Contribution has been received by Licensor and\n      subsequently incorporated within the Work.\n\n   2. Grant of Copyright License. Subject to the terms and conditions of\n      this License, each Contributor hereby grants to You a perpetual,\n      worldwide, non-exclusive, no-charge, royalty-free, irrevocable\n      copyright license to reproduce, prepare Derivative Works of,\n      publicly display, publicly perform, sublicense, and distribute the\n      Work and such Derivative Works in Source or Object form.\n\n   3. Grant of Patent License. Subject to the terms and conditions of\n      this License, each Contributor hereby grants to You a perpetual,\n      worldwide, non-exclusive, no-charge, royalty-free, irrevocable\n      (except as stated in this section) patent license to make, have made,\n      use, offer to sell, sell, import, and otherwise transfer the Work,\n      where such license applies only to those patent claims licensable\n      by such Contributor that are necessarily infringed by their\n      Contribution(s) alone or by combination of their Contribution(s)\n      with the Work to which such Contribution(s) was submitted. If You\n      institute patent litigation against any entity (including a\n      cross-claim or counterclaim in a lawsuit) alleging that the Work\n      or a Contribution incorporated within the Work constitutes direct\n      or contributory patent infringement, then any patent licenses\n      granted to You under this License for that Work shall terminate\n      as of the date such litigation is filed.\n\n   4. Redistribution. You may reproduce and distribute copies of the\n      Work or Derivative Works thereof in any medium, with or without\n      modifications, and in Source or Object form, provided that You\n      meet the following conditions:\n\n      (a) You must give any other recipients of the Work or\n          Derivative Works a copy of this License; and\n\n      (b) You must cause any modified files to carry prominent notices\n          stating that You changed the files; and\n\n      (c) You must retain, in the Source form of any Derivative Works\n          that You distribute, all copyright, patent, trademark, and\n          attribution notices from the Source form of the Work,\n          excluding those notices that do not pertain to any part of\n          the Derivative Works; and\n\n      (d) If the Work includes a "NOTICE" text file as part of its\n          distribution, then any Derivative Works that You distribute must\n          include a readable copy of the attribution notices contained\n          within such NOTICE file, excluding those notices that do not\n          pertain to any part of the Derivative Works, in at least one\n          of the following places: within a NOTICE text file distributed\n          as part of the Derivative Works; within the Source form or\n          documentation, if provided along with the Derivative Works; or,\n          within a display generated by the Derivative Works, if and\n          wherever such third-party notices normally appear. The contents\n          of the NOTICE file are for informational purposes only and\n          do not modify the License. You may add Your own attribution\n          notices within Derivative Works that You distribute, alongside\n          or as an addendum to the NOTICE text from the Work, provided\n          that such additional attribution notices cannot be construed\n          as modifying the License.\n\n      You may add Your own copyright statement to Your modifications and\n      may provide additional or different license terms and conditions\n      for use, reproduction, or distribution of Your modifications, or\n      for any such Derivative Works as a whole, provided Your use,\n      reproduction, and distribution of the Work otherwise complies with\n      the conditions stated in this License.\n\n   5. Submission of Contributions. Unless You explicitly state otherwise,\n      any Contribution intentionally submitted for inclusion in the Work\n      by You to the Licensor shall be under the terms and conditions of\n      this License, without any additional terms or conditions.\n      Notwithstanding the above, nothing herein shall supersede or modify\n      the terms of any separate license agreement you may have executed\n      with Licensor regarding such Contributions.\n\n   6. Trademarks. This License does not grant permission to use the trade\n      names, trademarks, service marks, or product names of the Licensor,\n      except as required for reasonable and customary use in describing the\n      origin of the Work and reproducing the content of the NOTICE file.\n\n   7. Disclaimer of Warranty. Unless required by applicable law or\n      agreed to in writing, Licensor provides the Work (and each\n      Contributor provides its Contributions) on an "AS IS" BASIS,\n      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or\n      implied, including, without limitation, any warranties or conditions\n      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A\n      PARTICULAR PURPOSE. You are solely responsible for determining the\n      appropriateness of using or redistributing the Work and assume any\n      risks associated with Your exercise of permissions under this License.\n\n   8. Limitation of Liability. In no event and under no legal theory,\n      whether in tort (including negligence), contract, or otherwise,\n      unless required by applicable law (such as deliberate and grossly\n      negligent acts) or agreed to in writing, shall any Contributor be\n      liable to You for damages, including any direct, indirect, special,\n      incidental, or consequential damages of any character arising as a\n      result of this License or out of the use or inability to use the\n      Work (including but not limited to damages for loss of goodwill,\n      work stoppage, computer failure or malfunction, or any and all\n      other commercial damages or losses), even if such Contributor\n      has been advised of the possibility of such damages.\n\n   9. Accepting Warranty or Additional Liability. While redistributing\n      the Work or Derivative Works thereof, You may choose to offer,\n      and charge a fee for, acceptance of support, warranty, indemnity,\n      or other liability obligations and/or rights consistent with this\n      License. However, in accepting such obligations, You may act only\n      on Your own behalf and on Your sole responsibility, not on behalf\n      of any other Contributor, and only if You agree to indemnify,\n      defend, and hold each Contributor harmless for any liability\n      incurred by, or claims asserted against, such Contributor by reason\n      of your accepting any such warranty or additional liability.\n\n   END OF TERMS AND CONDITIONS\n\n   APPENDIX: How to apply the Apache License to your work.\n\n      To apply the Apache License to your work, attach the following\n      boilerplate notice, with the fields enclosed by brackets "[]"\n      replaced with your own identifying information. (Don\'t include\n      the brackets!)  The text should be enclosed in the appropriate\n      comment syntax for the file format. We also recommend that a\n      file or class name and description of purpose be included on the\n      same "printed page" as the copyright notice for easier\n      identification within third-party archives.\n\n   Copyright 2022-2026 Matter.js Authors\n\n   Licensed under the Apache License, Version 2.0 (the "License");\n   you may not use this file except in compliance with the License.\n   You may obtain a copy of the License at\n\n       http://www.apache.org/licenses/LICENSE-2.0\n\n   Unless required by applicable law or agreed to in writing, software\n   distributed under the License is distributed on an "AS IS" BASIS,\n   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.\n   See the License for the specific language governing permissions and\n   limitations under the License.\n\n\n@matter/main 0.18.1 — Apache-2.0\nLicense text is reproduced above.\n\n@matter/model 0.18.1 — Apache-2.0\nLicense text is reproduced above.\n\n@matter/node 0.18.1 — Apache-2.0\nLicense text is reproduced above.\n\n@matter/nodejs 0.18.1 — Apache-2.0\nLicense text is reproduced above.\n\n@matter/protocol 0.18.1 — Apache-2.0\nLicense text is reproduced above.\n\n@matter/types 0.18.1 — Apache-2.0\nLicense text is reproduced above.\n\n@noble/ciphers 2.4.0 — MIT\nThe MIT License (MIT)\n\nCopyright (c) 2022 Paul Miller (https://paulmillr.com)\nCopyright (c) 2016 Thomas Pornin <pornin@bolet.org>\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the “Software”), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in\nall copies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN\nTHE SOFTWARE.\n\n@noble/curves 2.4.0 — MIT\nThe MIT License (MIT)\n\nCopyright (c) 2022 Paul Miller (https://paulmillr.com)\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the “Software”), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in\nall copies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN\nTHE SOFTWARE.\n\n@noble/hashes 2.4.0 — MIT\nLicense text is reproduced above.\n\n@noble/post-quantum 0.7.1 — MIT\nThe MIT License (MIT)\n\nCopyright (c) 2024 Paul Miller (https://paulmillr.com)\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the “Software”), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in\nall copies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN\nTHE SOFTWARE.\n'}
BUILTINS = frozenset(('play','pause','stop','toggle','next','previous','volume','volume_up',
                     'volume_down','mute','unmute','shuffle_on','shuffle_off',
                     'favorite_on','favorite_off','rating','rating_full','rating_clear'))


def app_root(app):
    return Path(app.__file__.split('::', 1)[0]).resolve().parent


def unique(path):
    path = Path(path); candidate = path; number = 0
    while candidate.exists():
        number += 1
        candidate = path.with_name(path.stem + f' ({number})' + path.suffix)
    return candidate


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''): value.update(chunk)
    return value.hexdigest()


def replace(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() == data: return
        backup = unique(path.with_name(path.name + datetime.now().strftime('.bak.%Y%m%d%H%M.replaced-by-chatgpt.bak')))
        shutil.copy2(path, backup)
        if sha(path) != sha(backup): raise OSError('Could not verify Matter replacement backup')
    stage = unique(path.with_name(path.name + '.' + secrets.token_hex(6) + '.tmp'))
    with stage.open('xb') as target:
        target.write(data); target.flush(); os.fsync(target.fileno())
    os.replace(stage, path)


def write_json(path, value):
    replace(path, (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def read_json(path, default):
    try: return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except FileNotFoundError: return default
    except (ValueError, OSError): raise ValueError('Matter configuration is unreadable; restore its private backup or reset configuration') from None


class FileLock:
    """An OS-released lock, including after a crash. Lock content has no credentials."""
    def __init__(self, path): self.path = Path(path); self.file = None
    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = self.path.open('a+b')
        try:
            if os.name == 'nt':
                import msvcrt
                self.file.seek(0); msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file.close(); self.file = None
            raise RuntimeError('Another PAFPlayer owns this Matter operation') from None
        return self
    def close(self):
        if self.file:
            self.file.close(); self.file = None
    def __enter__(self): return self.acquire()
    def __exit__(self, *_): self.close()


def validate_commands(config):
    if not isinstance(config, dict) or config.get('schema') != 1: raise ValueError('Expected Matter commands schema 1')
    endpoints = config.get('endpoints')
    if not isinstance(endpoints, list) or not 1 <= len(endpoints) <= 32: raise ValueError('Use 1–32 Matter endpoints')
    external = config.get('external_commands', {})
    if not isinstance(external, dict): raise ValueError('Expected an external command allowlist')
    ids = set()
    for definition in endpoints:
        if not isinstance(definition, dict): raise ValueError('Invalid Matter endpoint')
        identity = definition.get('id', '')
        if not isinstance(identity, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,31}', identity) or identity in ids: raise ValueError('Endpoint IDs must be unique stable lowercase names')
        ids.add(identity)
        if definition.get('kind') not in ('momentary','switch','level'): raise ValueError('Unsupported Matter endpoint kind')
        if definition.get('device') not in (None,'speaker') or (definition.get('device')=='speaker' and definition['kind']!='level'): raise ValueError('Speaker endpoints must use level controls')
        name = definition.get('name')
        if not isinstance(name, str) or not 1 <= len(name) <= 32 or any(ord(c) < 32 for c in name): raise ValueError('Endpoint names must contain 1–32 printable characters')
        keys = ('on',) if definition['kind'] == 'momentary' else ('on','off','command') if definition['kind'] == 'level' else ('on','off')
        for key in keys:
            command = definition.get(key)
            if command not in BUILTINS and command not in external: raise ValueError('Endpoint references an unknown allowlisted command')
        if definition.get('state') not in (None,'playing','volume','muted','shuffle','favorite','rating'): raise ValueError('Unsupported endpoint state source')
    for name, command in external.items():
        if name in BUILTINS or not re.fullmatch(r'[a-z][a-z0-9_]{0,31}', name): raise ValueError('Invalid external command name')
        argv = command.get('argv') if isinstance(command, dict) else None
        if not isinstance(argv, list) or not argv or len(argv) > 30 or any(not isinstance(x, str) or not x or len(x)>4096 for x in argv): raise ValueError('External commands require a fixed argv list')
        if any('{' in x.replace('{value}','') or '}' in x.replace('{value}','') for x in argv): raise ValueError('Only numeric {value} substitution is supported')
    return config


class Provisioner:
    def __init__(self, root, progress=lambda *_: None, cancel=None):
        self.root = Path(root); self.progress = progress
        self.cancel = cancel or threading.Event()
        self.integration = self.root/'integrations'/'matter'
        self.private = self.integration/'data'/'private'
        self.runtime = self.root/'runtime'/'matter'/MATTER_VERSION
        self.node = self.root/'runtime'/'node'/f'node-v{NODE_VERSION}-win-{self.architecture()}'/'node.exe'

    @staticmethod
    def architecture():
        machine = platform.machine().casefold()
        if machine in ('amd64','x86_64'): return 'x64'
        if machine in ('arm64','aarch64'): return 'arm64'
        raise RuntimeError('Matter runtime currently supports Windows x64 and ARM64')

    def download(self, url, destination, expected=None):
        destination = Path(destination); destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_file() and expected and sha(destination) == expected: return destination
        if destination.exists(): destination.rename(unique(destination.with_name(destination.name + '.interrupted')))
        stage = unique(destination.with_name(destination.name + '.part'))
        try:
            with urllib.request.urlopen(url, timeout=60) as source, stage.open('xb') as target:
                total = int(source.headers.get('Content-Length') or 0); done = 0; previous = -1
                while True:
                    if self.cancel.is_set(): raise RuntimeError('Matter installation cancelled; retry Install or Enable when ready')
                    chunk = source.read(1024 * 1024)
                    if not chunk: break
                    target.write(chunk); done += len(chunk)
                    percent = int(done * 100 / total) if total else 0
                    if percent != previous:
                        previous = percent
                        self.progress(f'Downloading portable Node: {done/1048576:.1f} / {total/1048576:.1f} MiB', percent)
            if expected and sha(stage) != expected: raise ValueError('Node ZIP checksum mismatch; retry installation')
            stage.rename(destination)
        except Exception:
            if stage.exists(): stage.rename(unique(stage.with_name(stage.name + '.interrupted')))
            raise
        return destination

    def node_ready(self):
        if not self.node.is_file(): return False
        try:
            return subprocess.check_output([str(self.node),'--version'], text=True, timeout=10, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).strip() == 'v'+NODE_VERSION
        except (OSError, subprocess.SubprocessError): return False

    def lock_digest(self): return sha(self.integration/'package-lock.json')

    def move_tree(self, source, destination):
        source, destination = Path(source), Path(destination)
        root = self.root.resolve()
        if not source.resolve().is_relative_to(root) or not destination.resolve().is_relative_to(root):
            raise RuntimeError('Matter runtime move would leave the application directory')
        if destination.exists(): raise RuntimeError('Matter runtime move destination already exists')
        source.rename(destination)

    def ready(self):
        if not self.node_ready(): return False
        try:
            return ((self.runtime/'complete').read_text() == self.lock_digest()
                    and (self.runtime/'node_modules/@matter/nodejs/dist/cjs/index.js').is_file())
        except OSError: return False

    def install(self):
        if os.name != 'nt': raise RuntimeError('Automatic Matter provisioning currently supports Windows 10/11')
        with FileLock(self.private/'install.lock'):
            if self.ready(): self.progress('Matter runtime is already installed',100); return
            if not self.node_ready():
                name = f'node-v{NODE_VERSION}-win-{self.architecture()}.zip'
                base = f'https://nodejs.org/dist/v{NODE_VERSION}/'
                self.progress('Checking official Node.js SHA-256 checksums',0)
                with urllib.request.urlopen(base+'SHASUMS256.txt',timeout=30) as source: checksums = source.read(1024*1024).decode('ascii')
                expected = next((line.split()[0] for line in checksums.splitlines() if line.split()[-1]==name),None)
                if not expected or not re.fullmatch('[0-9a-f]{64}',expected): raise ValueError('Official Node checksum is missing')
                archive = self.download(base+name,self.root/'runtime/node'/name,expected)
                stage = unique(self.root/'runtime/node'/('extract-'+secrets.token_hex(6)))
                stage.mkdir()
                with zipfile.ZipFile(archive) as source:
                    for item in source.infolist():
                        if not (stage/item.filename).resolve().is_relative_to(stage.resolve()): raise ValueError('Unsafe Node archive path')
                    source.extractall(stage)
                unpacked = stage/name[:-4]
                if self.node.parent.exists(): self.move_tree(self.node.parent,unique(self.node.parent.with_name(self.node.parent.name+'.old')))
                self.move_tree(unpacked,self.node.parent)
                if not self.node_ready(): raise RuntimeError('Portable Node did not pass its version check')
            self.progress('Installing pinned Matter.js dependencies',0)
            stage = unique(self.runtime.with_name(self.runtime.name+'.installing'))
            stage.mkdir(parents=True)
            for name in ('package.json','package-lock.json'): shutil.copy2(self.integration/name,stage/name)
            env = dict(os.environ, PATH=str(self.node.parent)+os.pathsep+os.environ.get('PATH',''),
                       npm_config_cache=str(self.root/'runtime/matter/npm-cache'), npm_config_update_notifier='false',
                       npm_config_logs_dir=str(self.private/'npm-logs'), npm_config_logs_max='0')
            command = [str(self.node),str(self.node.parent/'node_modules/npm/bin/npm-cli.js'),
                       'ci','--omit=dev','--include=optional','--ignore-scripts','--no-audit','--no-fund','--logs-max=0','--registry=https://registry.npmjs.org']
            # npm output can contain user paths. Only fixed progress and a useful retry message reach logs/UI.
            process = subprocess.Popen(command,cwd=stage,env=env,stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            deadline = time.monotonic()+600
            try:
                while process.poll() is None:
                    if self.cancel.wait(.2): raise RuntimeError('Matter installation cancelled; retry Install or Enable when ready')
                    if time.monotonic()>=deadline: raise RuntimeError('Matter installation timed out; check network access and retry')
                if process.returncode: raise RuntimeError('Matter dependency installation failed. Check access to registry.npmjs.org, then retry Enable or Install.')
            finally:
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=2)
                    except subprocess.TimeoutExpired: process.kill();process.wait(timeout=2)
            probe_code = ("const {config}=require('@matter/nodejs/config');config.defaultStoragePath="
                          +json.dumps(str(self.private/'storage'))+";config.loadConfigFile=false;require('@matter/main');require('@matter/nodejs')")
            probe = subprocess.run([str(self.node),'-e',probe_code],cwd=stage,
                                   capture_output=True,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if probe.returncode: raise RuntimeError('Installed Matter packages failed their import check; retry installation')
            (stage/'complete').write_text(self.lock_digest())
            if self.runtime.exists(): self.move_tree(self.runtime,unique(self.runtime.with_name(self.runtime.name+'.old')))
            self.move_tree(stage,self.runtime)
            self.progress('Matter runtime installed',100)


class Manager:
    def __init__(self, runtime, root=None):
        self.runtime = runtime; self.app = runtime.app
        self.root = Path(root) if root else app_root(self.app)
        self.integration = self.root/'integrations/matter'
        self.private = self.integration/'data/private'
        config_error = False
        try:
            self.config = read_json(self.private/'config.json',{'enabled':False,'port':5540})
            if (not isinstance(self.config,dict) or type(self.config.get('enabled')) is not bool
                    or type(self.config.get('port')) is not int or not 1024<=self.config['port']<=65535):
                raise ValueError('Invalid Matter configuration')
        except ValueError:
            self.config = {'enabled':False,'port':5540}; config_error = True
        self.lock = threading.RLock(); self.write_lock = threading.Lock()
        self.process = None; self.worker = None; self.stopping = threading.Event()
        self.operation_lock = threading.Lock(); self.owner_lock = None
        self.phase = 'Matter configuration is unreadable; restore its private backup or enable to replace it.' if config_error else 'Disabled'
        self.percent = 0; self.history = deque(maxlen=30)
        self.manual = ''; self.qr = ''; self.commissioned = False
        self.last_volume = 100; self.generation = 0

    def assets(self):
        self.integration.mkdir(parents=True,exist_ok=True)
        for name, text in ASSETS.items():
            path = self.integration/name
            if not path.exists():
                with path.open('x',encoding='utf-8',newline='\n') as target: target.write(text)
            elif name != 'commands.json' and path.read_text(encoding='utf-8-sig') != text:
                replace(path,text.encode('utf-8'))

    def progress(self, text, percent=0):
        with self.lock:
            self.phase = text; self.percent = percent; self.history.append(text)

    def eligible(self):
        instance = getattr(self.runtime,'instance',None)
        return bool(instance and instance.owns())

    def commands(self):
        source = self.private/'commands.json'
        return validate_commands(read_json(source,read_json(self.integration/'commands.json',{})))

    def settings(self):
        identity = read_json(self.private/'identity.json',None)
        if identity is None:
            # Matter excludes these weak/test passcodes; generate a new private code.
            banned = {0,11111111,22222222,33333333,44444444,55555555,66666666,77777777,88888888,99999999,12345678,87654321}
            pin = secrets.randbelow(99999997)+1
            while pin in banned: pin = secrets.randbelow(99999997)+1
            identity = {'identity':secrets.token_hex(16),'passcode':pin,'discriminator':secrets.randbelow(4096)}
            write_json(self.private/'identity.json',identity)
        return dict(identity,port=self.config.get('port',5540),commands=self.commands())

    def status(self, *, pairing=False):
        with self.lock:
            data = {'enabled':bool(self.config.get('enabled')), 'eligible':self.eligible(),
                    'running':bool(self.process and self.process.poll() is None), 'phase':self.phase,
                    'percent':self.percent,'progress':list(self.history),'port':self.config.get('port',5540),
                    'commissioned':self.commissioned,'node_version':NODE_VERSION,'matter_version':MATTER_VERSION,
                    'development_only':True,'vendor_id':'0xFFF1','product_id':'0x8000'}
            if pairing: data.update(manual=self.manual,qr=self.qr)
            return data

    def configure(self, payload):
        operation = payload.get('op','status')
        if operation == 'status': return self.status()
        if operation == 'pairing': return self.status(pairing=True)
        if operation not in ('enable','disable','install','restart','commission','uninstall','reset-pairing'): raise ValueError('Unknown Matter operation')
        if operation != 'install' and getattr(self.runtime,'instance',None) is not None and not self.eligible():
            raise ValueError('Change Matter settings on the official main PAFPlayer')
        if 'port' in payload:
            port = payload['port']
            if type(port) is not int or not 1024 <= port <= 65535: raise ValueError('Matter port must be an integer from 1024 to 65535')
            self.config['port'] = port
        if operation in ('enable','disable'):
            self.config['enabled'] = operation == 'enable'
            write_json(self.private/'config.json',self.config)
        if operation in ('enable','restart'): self.recovering = False
        if operation in ('uninstall','reset-pairing'):
            required = 'RESET PAIRING' if operation == 'reset-pairing' else 'UNINSTALL MATTER'
            if payload.get('confirm') != required: raise ValueError('Type '+required+' to confirm')
        if operation == 'commission':
            if not self.process: raise ValueError('Start Matter before opening its commissioning window')
            self.send({'type':'commission'}); return self.status()
        if operation in ('enable','restart') and not self.eligible():
            self.progress('Enabled for the next official PAFPlayer session. Start the main player to pair.',0)
            return self.status()
        if operation == 'disable':
            self.stopping.set()
        if self.worker and self.worker.is_alive():
            if operation in ('enable','disable','install'): return self.status()
            raise ValueError('A Matter operation is still running. Disable to cancel it, then retry.')
        if operation in ('enable','install','restart'): self.stopping.clear()
        if operation in ('enable','install','restart'): self.progress('Preparing Matter runtime',0)
        def run():
            if not self.operation_lock.acquire(blocking=False): return
            try:
                if operation in ('disable','uninstall','reset-pairing','restart'): self.stop()
                if operation == 'uninstall':
                    self.config['enabled'] = False; write_json(self.private/'config.json',self.config)
                    with FileLock(self.private/'bridge.lock'), FileLock(self.private/'install.lock'):
                        path = self.root/'runtime/matter'
                        if path.exists(): self.recycle(path)
                    self.progress('Matter runtime recycled; shared Node and pairing data retained',0)
                elif operation == 'reset-pairing':
                    self.config['enabled'] = False; write_json(self.private/'config.json',self.config)
                    with FileLock(self.private/'bridge.lock'):
                        for name in ('identity.json','storage'):
                            path = self.private/name
                            if path.exists(): self.recycle(path)
                        # Backups can contain pairing secrets; they stay in private but
                        # are deliberately never read when creating the replacement identity.
                    self.manual = self.qr = ''; self.commissioned = False
                    self.progress('Pairing reset. Enable Matter and pair again.',0)
                elif operation == 'disable': self.progress('Disabled; installed runtime and pairing retained',0)
                else:
                    self.assets()
                    Provisioner(self.root,self.progress,cancel=self.stopping).install()
                    if operation != 'install' and self.config.get('enabled'): self.start()
            except Exception as exc:
                # Do not include exception strings which may contain paths, credentials, or library logs.
                safe = str(exc) if isinstance(exc,(ValueError,RuntimeError)) else 'Matter operation failed ('+type(exc).__name__+'). Check network access and retry.'
                self.progress(safe,0)
            finally: self.operation_lock.release()
        self.worker = threading.Thread(target=run,name='paf-matter-operation',daemon=True)
        self.worker.start()
        return self.status()

    def activate(self):
        if self.config.get('enabled') and self.eligible(): self.configure({'op':'enable'})

    def send(self, message):
        with self.write_lock:
            process = self.process
            if process and process.poll() is None:
                try: process.stdin.write(json.dumps(message,ensure_ascii=False)+'\n'); process.stdin.flush()
                except (OSError,ValueError): pass

    def start(self):
        settings = self.settings()
        with self.lock:
            if self.process and self.process.poll() is None: return
            if self.stopping.is_set() and not self.config.get('enabled'): return
            self.owner_lock = FileLock(self.private/'bridge.lock').acquire()
            self.stopping.clear(); self.generation += 1; generation = self.generation
            provision = Provisioner(self.root,self.progress)
            env = dict(os.environ,PAF_MATTER_RUNTIME=str(provision.runtime),PAF_MATTER_PRIVATE=str(self.private))
            try:
                self.process = subprocess.Popen([str(provision.node),str(self.integration/'bridge.js')],
                    cwd=self.private,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    text=True,encoding='utf-8',bufsize=1,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            except BaseException:
                self.owner_lock.close(); self.owner_lock = None; raise
            process = self.process
        self.progress('Starting Matter bridge',100)
        threading.Thread(target=self.read_child,args=(process,generation),name='paf-matter-events',daemon=True).start()
        self.send(dict(type='init',**settings))
        threading.Thread(target=self.maintain,args=(process,generation),name='paf-matter-state',daemon=True).start()

    def read_child(self, process, generation):
        try:
            while True:
                try: line = process.stdout.readline()
                except (OSError,ValueError): break
                if not line: break
                if len(line)>65536: continue
                try: event = json.loads(line)
                except ValueError: continue
                if generation != self.generation: break
                kind = event.get('event')
                if kind in ('ready','pairing'):
                    with self.lock:
                        self.manual = str(event.get('manual','')); self.qr = str(event.get('qr',''))
                        self.commissioned = bool(event.get('commissioned'))
                    self.progress('Matter running. Show pairing code on this computer to commission.',100)
                elif kind == 'status':
                    self.commissioned = bool(event.get('commissioned'))
                    self.progress('Matter running and paired' if self.commissioned else 'Matter running; not paired',100)
                elif kind == 'command':
                    try: self.dispatch(event.get('id'),event.get('command'),event.get('value')); ok = True
                    except Exception: ok = False
                    self.send({'type':'result','request':event.get('request'),'ok':ok})
                elif kind == 'error': self.progress('Matter operation failed. Check IPv6, UDP 5540, mDNS, and network permissions.',0)
        finally:
            with contextlib.suppress(OSError,ValueError): process.stdout.close()

    def maintain(self, process, generation):
        while not self.stopping.wait(1) and generation == self.generation:
            if process.poll() is not None:
                self.progress('Matter bridge stopped unexpectedly; retrying once',0)
                with contextlib.suppress(OSError,ValueError): process.stdin.close()
                with self.lock:
                    if self.owner_lock: self.owner_lock.close(); self.owner_lock = None
                    self.process = None
                if self.stopping.wait(3): return
                # One recovery per launch prevents a repeated failure from looping forever.
                if getattr(self,'recovering',False): self.progress('Matter stopped again. Use Restart after correcting the problem.',0); return
                self.recovering = True
                try: self.start()
                except Exception: self.progress('Matter could not restart. Use Restart to retry.',0)
                return
            try: values = self.player_state()
            except Exception: values = {}
            self.send({'type':'state','values':values})

    def player_state(self):
        server = getattr(self.runtime,'server',None)
        if not server: return {}
        snapshot = server.snapshot()
        actual_volume = max(0,min(400,int(snapshot.get('volume',0) or 0)))
        if actual_volume: self.last_volume = actual_volume
        volume = min(100,actual_volume)
        record = self.song_record()
        return {'playing':bool(snapshot.get('playing') and not snapshot.get('paused') and not snapshot.get('transport_stopped')),
                'volume':volume,'muted':volume==0,'shuffle':int(snapshot.get('shuffle_mode',0) or 0) not in (0,5),
                'favorite':bool(record.get('favorite')),'rating':int(record.get('rating',0))*20}

    def song_key(self):
        server = getattr(self.runtime,'server',None)
        audio = server.current_audio() if server else None
        if not audio: raise ValueError('No current song')
        return os.path.normcase(str(Path(audio).resolve()))

    def song_record(self):
        try: key = self.song_key()
        except ValueError: return {}
        return read_json(self.private/'song-preferences.json',{}).get(key,{})

    def dispatch(self, identity, command, value=None):
        config = self.commands()
        definition = next((item for item in config['endpoints'] if item['id']==identity),None)
        if not definition or command not in [definition.get(key) for key in ('on','off','command')]: raise ValueError('Command is not allowed for this endpoint')
        if command not in BUILTINS:
            if config.get('external_commands_enabled') is not True: raise ValueError('External command execution is disabled')
            return self.external(config['external_commands'][command],value)
        server = getattr(self.runtime,'server',None)
        if server is None: raise ValueError('No main player command queue')
        if command in ('favorite_on','favorite_off','rating','rating_full','rating_clear'):
            key = self.song_key(); records = read_json(self.private/'song-preferences.json',{})
            record = records.setdefault(key,{})
            if command in ('rating','rating_full','rating_clear'):
                record['rating'] = round(self.number(value)/20) if command=='rating' else 5 if command=='rating_full' else 0
            else: record['favorite'] = command == 'favorite_on'
            write_json(self.private/'song-preferences.json',records)
            self.runtime.note_external_activity('Song '+('rating saved' if command.startswith('rating') else 'favorite saved')+' via Matter')
            return True
        actions = {'play':self.app.WEB_PLAY,'pause':self.app.WEB_PAUSE,'stop':self.app.WEB_STOP,
                   'toggle':self.app.PAUSE_TOGGLE,'next':self.app.NEXT_FILE,'previous':self.app.PREVIOUS_FILE,
                   'volume_up':self.app.VOLUME_UP_5,'volume_down':self.app.VOLUME_DOWN_5,
                   'shuffle_on':self.app.WEB_SET_PREFIX+'shuffle_mode:1',
                   'shuffle_off':self.app.WEB_SET_PREFIX+'shuffle_mode:0'}
        if command in ('volume','mute','unmute'):
            state = self.player_state()
            amount = self.number(value) if command=='volume' else 0 if command=='mute' else self.last_volume
            action = self.app.WEB_SET_PREFIX+'volume:'+str(amount)
        else: action = actions[command]
        if not server.enqueue_action(action): raise RuntimeError('Player command queue rejected the action')
        self.runtime.note_external_activity('Matter '+command.replace('_',' '))
        return True

    @staticmethod
    def number(value):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=100: raise ValueError('Only numeric values from 0 to 100 are accepted')
        return round(value)

    def external(self, definition, value):
        argv = definition['argv']
        numeric = str(self.number(value)) if any('{value}' in item for item in argv) else None
        argv = [item.replace('{value}',numeric) if numeric is not None else item for item in argv]
        executable = Path(argv[0]); executable = executable if executable.is_absolute() else self.root/executable
        executable = executable.resolve()
        if not executable.is_file(): raise ValueError('Allowlisted executable does not exist')
        argv[0] = str(executable)
        if executable.suffix.casefold() == '.bat':
            if any(re.search(r'[&|<>^%!"\r\n]',item) for item in argv): raise ValueError('BAT command contains unsupported shell metacharacters')
            argv = [os.environ.get('COMSPEC','cmd.exe'),'/d','/s','/c','"'+subprocess.list2cmdline(argv)+'"']
        elif executable.suffix.casefold() not in ('.exe','.com'): raise ValueError('Use an EXE, BAT, or explicit Python/Perl interpreter executable')
        result = subprocess.run(argv,cwd=self.root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if result.returncode: raise RuntimeError('Allowlisted command failed')
        return True

    def stop(self):
        self.stopping.set(); self.send({'type':'stop'})
        with self.lock: process = self.process
        if process:
            try: process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.terminate(); process.wait(timeout=5)
            with contextlib.suppress(OSError): process.stdin.close()
            with contextlib.suppress(OSError): process.stdout.close()
        with self.lock:
            self.process = None; self.generation += 1
            if self.owner_lock: self.owner_lock.close(); self.owner_lock = None
            self.manual = self.qr = ''

    def close(self):
        self.config['enabled'] = False  # In-memory only: future launches retain saved preference.
        self.stop()
        worker = self.worker
        if worker and worker is not threading.current_thread(): worker.join(timeout=2)

    def recycle(self, path):
        target = Path(path).resolve()
        if not target.is_relative_to(self.root.resolve()):
            raise RuntimeError('Matter cleanup would leave the application directory')
        from send2trash import send2trash
        send2trash(str(target))


def get_manager(runtime):
    with runtime.lock:
        manager = getattr(runtime,'matter',None)
        if manager is None: manager = runtime.matter = Manager(runtime)
        return manager


def cli(app, arguments):
    operation = arguments[0] if arguments else 'status'
    if operation == 'start': operation = 'enable'
    if operation == 'stop': operation = 'disable'
    if len(arguments)>1 or operation not in ('status','install','enable','disable','restart','pairing','commission','reset-pairing','uninstall'):
        print('Usage: pafplayer --matter status|install|enable|disable|restart|pairing|commission|reset-pairing|uninstall'); return 2
    payload = {'op':operation}
    if operation in ('reset-pairing','uninstall'):
        required = 'RESET PAIRING' if operation=='reset-pairing' else 'UNINSTALL MATTER'
        if input('Type '+required+' to confirm: ').strip() != required: return 0
        payload['confirm'] = required
    runtime = app.paf_workflows()
    if operation != 'install':
        from PAFPlayer_instance import Instance
        try:
            result = Instance(runtime).forward({'matter':payload},timeout=5)
            print(json.dumps(result,ensure_ascii=False,indent=2)); return 0 if result.get('ok',True) else 1
        except (OSError,ValueError): pass
    manager = get_manager(runtime)
    if operation in ('pairing','commission','restart'):
        print('Start the official PAFPlayer, then repeat this command or open Matter in its web configuration.'); return 2
    manager.configure(payload)
    previous = None
    while manager.worker and manager.worker.is_alive():
        state = manager.status()
        if state['phase'] != previous: print(state['phase'],flush=True); previous = state['phase']
        manager.worker.join(.25)
    print(manager.status()['phase'],flush=True)
    return 0 if operation!='install' or Provisioner(manager.root).ready() else 1
