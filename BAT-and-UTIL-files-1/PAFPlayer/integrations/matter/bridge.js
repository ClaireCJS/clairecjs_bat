// Optional Matter.js bridge. The parent player owns command validation and execution.
// Pairing information travels only over the private parent/child pipe.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { createInterface } from 'node:readline';
import { createHash } from 'node:crypto';

const runtime = process.env.PAF_MATTER_RUNTIME;
const privateDir = process.env.PAF_MATTER_PRIVATE;
if (!runtime || !privateDir || path.basename(privateDir) !== 'private') throw Error('Private Matter paths required');
fs.mkdirSync(privateDir, { recursive: true });
const require = createRequire(path.join(runtime, 'package.json'));
// Configure the library BEFORE importing its platform bootstrap. Never use its home-directory defaults.
const { config } = require('@matter/nodejs/config');
config.defaultStoragePath = path.join(privateDir, 'storage');
config.loadConfigFile = false;
config.loadProcessArgv = false;
config.loadProcessEnv = false;
config.trapProcessSignals = false;
config.trapUnhandledErrors = false;
const { Endpoint, ServerNode, VendorId, Logger } = require('@matter/main');
const { BridgedDeviceBasicInformationServer } = require('@matter/main/behaviors/bridged-device-basic-information');
const { OnOffPlugInUnitDevice, OnOffPlugInUnitRequirements } = require('@matter/main/devices/on-off-plug-in-unit');
const { DimmablePlugInUnitDevice, DimmablePlugInUnitRequirements } = require('@matter/main/devices/dimmable-plug-in-unit');
const { SpeakerDevice, SpeakerRequirements } = require('@matter/main/devices/speaker');
const { AggregatorEndpoint } = require('@matter/main/endpoints/aggregator');
// Library logs include credentials during startup; use only the structured messages below.
Logger.level = 'fatal';
Logger.log = () => {};

const send = value => process.stdout.write(JSON.stringify(value) + '\n');
const pending = new Map();
let sequence = 0, server, closing = false, lastParent = Date.now();
function execute(id, command, value) {
    const request = ++sequence;
    return new Promise((resolve, reject) => {
        const timer = setTimeout(() => { pending.delete(request); reject(Error('Player did not acknowledge command')); }, 4000);
        pending.set(request, { resolve, reject, timer });
        send({ event: 'command', request, id, command, value });
    });
}

// Override controller command handlers, not state-change observers. Status synchronization
// and resetting a momentary endpoint therefore cannot execute a player command again.
function switchBehavior(definition) {
    const Base = definition.device === 'speaker' ? SpeakerRequirements.OnOffServer : OnOffPlugInUnitRequirements.OnOffServer;
    return class PlayerSwitch extends Base {
        async on() {
            await execute(definition.id, definition.on, true);
            this.state.onOff = definition.kind !== 'momentary';
        }
        async off() {
            if (definition.kind !== 'momentary') await execute(definition.id, definition.off, false);
            this.state.onOff = false;
        }
        async toggle() {
            if (definition.kind === 'momentary' || !this.state.onOff) await this.on();
            else await this.off();
        }
    };
}
function levelBehavior(definition) {
    const Base = definition.device === 'speaker' ? SpeakerRequirements.LevelControlServer : DimmablePlugInUnitRequirements.LevelControlServer;
    return class PlayerLevel extends Base {
        async moveToLevelLogic(level) {
            const percent = Math.round(Math.max(0, Math.min(254, level)) / 254 * 100);
            await execute(definition.id, definition.command, percent);
            this.state.currentLevel = Math.max(1, level);
        }
    };
}

const endpoints = new Map();
let definitions = [];
async function createNode(settings) {
    definitions = settings.commands.endpoints;
    server = await ServerNode.create({
        id: 'pafplayer',
        network: { port: settings.port },
        commissioning: { passcode: settings.passcode, discriminator: settings.discriminator },
        productDescription: { name: 'PAFPlayer experimental bridge', deviceType: AggregatorEndpoint.deviceType },
        basicInformation: {
            vendorName: 'PAFPlayer', vendorId: VendorId(0xfff1), productId: 0x8000,
            nodeLabel: 'PAFPlayer', productName: 'PAFPlayer experimental bridge',
            serialNumber: settings.identity, uniqueId: settings.identity,
        },
    });
    server.lifecycle.commissioned.on(() => send({event:'status',commissioned:true}));
    server.lifecycle.decommissioned.on(() => send({event:'status',commissioned:false}));
    const aggregator = new Endpoint(AggregatorEndpoint, { id: 'commands' });
    await server.add(aggregator);
    for (const definition of definitions) {
        const Switch = switchBehavior(definition);
        const Level = definition.kind === 'level' ? levelBehavior(definition) : null;
        let type = OnOffPlugInUnitDevice.with(Switch, BridgedDeviceBasicInformationServer);
        if (definition.kind === 'level') type = (definition.device === 'speaker' ? SpeakerDevice : DimmablePlugInUnitDevice).with(Switch, Level, BridgedDeviceBasicInformationServer);
        const endpoint = new Endpoint(type, {
            id: definition.id,
            bridgedDeviceBasicInformation: { nodeLabel: definition.name, productName: definition.name,
                uniqueId: createHash('sha256').update(settings.identity + '-' + definition.id).digest('hex').slice(0,32), reachable: true },
            onOff: { onOff: false },
            ...(definition.kind === 'level' ? { levelControl: { currentLevel: 1 } } : {}),
        });
        await aggregator.add(endpoint);
        endpoints.set(definition.id, { endpoint, Switch, Level });
    }
    if (!settings.offline) await server.start();
    const codes = server.state.commissioning.pairingCodes;
    send({ event: 'ready', commissioned: server.lifecycle.isCommissioned,
        manual: codes.manualPairingCode, qr: codes.qrPairingCode,
        endpoints: definitions.length, rss: process.memoryUsage().rss });
}

async function synchronize(values) {
    for (const definition of definitions) {
        if (!definition.state || !(definition.state in values)) continue;
        const { endpoint } = endpoints.get(definition.id);
        const value = values[definition.state];
        const onOff = definition.kind === 'level' ? Number(value) > 0 : Boolean(value);
        const update = { onOff: { onOff } };
        if (definition.kind === 'level') update.levelControl = { currentLevel: Math.max(1, Math.min(254, Math.round(Number(value) * 254 / 100))) };
        await endpoint.set(update);
    }
}

async function close() {
    if (closing) return;
    closing = true;
    for (const request of pending.values()) { clearTimeout(request.timer); request.reject(Error('Bridge stopping')); }
    pending.clear();
    try { if (server) await server.close(); } finally { process.exit(0); }
}
const input = createInterface({ input: process.stdin, crlfDelay: Infinity });
let chain = Promise.resolve();
input.on('line', line => {
    if (line.length > 65536) return;
    let message;
    try { message = JSON.parse(line); } catch { return; }
    lastParent = Date.now();
    // Acknowledgements must bypass the serialized operation queue to avoid deadlock.
    if (message.type === 'result') {
        const request = pending.get(message.request);
        if (request) { clearTimeout(request.timer); pending.delete(message.request); message.ok ? request.resolve() : request.reject(Error('Player rejected command')); }
        return;
    }
    if (message.type === 'stop') { close(); return; }
    chain = chain.then(async () => {
        if (message.type === 'init') await createNode(message);
        else if (message.type === 'state' && server) await synchronize(message.values);
        else if (message.type === 'commission' && server) {
            await server.act(agent => agent.commissioning.enterCommissionableMode());
            send({ event: 'pairing', commissioned: server.lifecycle.isCommissioned, ...{
                manual: server.state.commissioning.pairingCodes.manualPairingCode,
                qr: server.state.commissioning.pairingCodes.qrPairingCode } });
        } else if (message.type === 'probe' && process.env.PAF_MATTER_TEST === '1') {
            const item = endpoints.get(message.id);
            await item.endpoint.act(agent => agent.get(item.Switch).on());
            send({ event: 'probe-done', on: item.endpoint.state.onOff.onOff });
        } else if (message.type === 'probe-level' && process.env.PAF_MATTER_TEST === '1') {
            const item = endpoints.get(message.id);
            await item.endpoint.act(agent => agent.get(item.Level).moveToLevelWithOnOff({level:message.value,transitionTime:0,optionsMask:0,optionsOverride:0}));
            send({ event: 'probe-level-done', level:item.endpoint.state.levelControl.currentLevel });
        }
    }).catch(() => {
        send({ event: 'error', message: 'Matter operation failed. Check IPv6, port availability, and local network access.' });
        if (message.type === 'init') close();
    });
});
input.on('close', close);
process.on('SIGTERM', close);
process.on('SIGINT', close);
setInterval(() => { if (Date.now() - lastParent > 20000) close(); }, 5000).unref();
send({ event: 'loaded' });
