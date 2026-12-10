"""Windows toast notifications, sent through PowerShell in the background.

The first notification registers an app name ("Prayer Times") under
HKCU\\Software\\Classes\\AppUserModelId so the toast is labelled with it instead of
"Windows PowerShell". Nothing outside the current user's registry hive is touched.
"""

import base64
import subprocess
import sys
from xml.sax.saxutils import escape

APP_ID = "Fenn.PrayerTimes"
_NO_WINDOW = 0x08000000

_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$key = 'HKCU:\SOFTWARE\Classes\AppUserModelId\{app_id}'
if (-not (Test-Path $key)) {{
    New-Item -Path $key -Force | Out-Null
    New-ItemProperty -Path $key -Name DisplayName -Value 'Prayer Times' -PropertyType String -Force | Out-Null
}}
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml('{xml}')
$toast = New-Object Windows.UI.Notifications.ToastNotification $xml
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{app_id}').Show($toast)
"""


def toast_xml(title, body, silent=False, button=None):
    """The toast's XML. `button` adds one button that simply dismisses the notification
    (handled by Windows itself, so nothing has to be running to answer it)."""
    audio = '<audio silent="true"/>' if silent else ""
    actions = (f'<actions><action content="{escape(button, {chr(34): "&quot;"})}" '
               f'activationType="system" arguments="dismiss"/></actions>') if button else ""
    return (f'<toast><visual><binding template="ToastGeneric"><text>{escape(title)}</text>'
            f'<text>{escape(body)}</text></binding></visual>{actions}{audio}</toast>')


def _command(title, body, silent, button):
    script = _SCRIPT.format(app_id=APP_ID, xml=toast_xml(title, body, silent, button).replace("'", "''"))
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    return ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand", encoded]


def toast(title, body, silent=False, button=None):
    """Shows a notification. Returns immediately; False if it cannot be sent."""
    if sys.platform != "win32":
        return False
    try:
        subprocess.Popen(_command(title, body, silent, button), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_NO_WINDOW)
        return True
    except OSError:
        return False


def toast_blocking(title, body, silent=False, button=None, timeout=20):
    """Like toast(), but waits and returns (ok, error text). For tests."""
    done = subprocess.run(_command(title, body, silent, button), capture_output=True, text=True,
                          timeout=timeout, creationflags=_NO_WINDOW)
    return done.returncode == 0, done.stderr.strip()
