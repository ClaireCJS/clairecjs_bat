"""Read-only live verification using a closed monitor's saved browser session."""
import importlib.util
import json
import sys
from pathlib import Path
from PySide6.QtCore import QTimer,QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile

root=Path(sys.argv[1]); source=Path(sys.argv[2])
spec=importlib.util.spec_from_file_location('monitor',source)
monitor=importlib.util.module_from_spec(spec);spec.loader.exec_module(monitor)
app=QApplication(sys.argv)
profile=QWebEngineProfile('fetlife-monitor',app)
profile.setPersistentStoragePath(str(root/'runtime/browser/profile'))
profile.setCachePath(str(root/'runtime/browser/cache'))
profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
page=QWebEnginePage(profile,app)
completed=False
def done(value):
 global completed
 result=json.loads(value)
 print(json.dumps({'version':monitor.VERSION,'state':result.get('state'),'unread':result.get('count'),'sender_count':len(result.get('senders',[])),'url':page.url().toString()}),flush=True)
 completed=result.get('state')=='ok'
 app.exit(0 if completed else 1)
page.loadFinished.connect(lambda ok:QTimer.singleShot(5000,lambda:page.runJavaScript(monitor.EXTRACT.replace('CONFIG',json.dumps(monitor.DEFAULTS)),done)))
page.load(QUrl(monitor.DEFAULTS['inbox_url']))
QTimer.singleShot(35000,lambda:app.exit(2))
code=app.exec();page.deleteLater();app.processEvents()
raise SystemExit(code if completed else 2)
