# Prayer Times for Fenn

Prayer times on **Fenn's taskbar**. The bar shows the next prayer with a live countdown. Click it to open a widget with today's five prayers, the sun and moon, the Hijri date and the settings. Hover it for a quick card.

<p align="center">
  <img src="docs/images/taskbar-en.png" alt="Taskbar item" height="56">
</p>

<p align="center">
  <img src="docs/images/popup-en.png" alt="Widget by day" width="300">
  &nbsp;
  <img src="docs/images/popup-night-en.png" alt="Widget by night" width="300">
</p>

## Features

- **Detect my location in one tap.** The button uses Windows Location when it is on (GPS or Wi-Fi, nothing is sent by the plugin), and otherwise asks your internet connection for an approximate place. The result is matched with the built-in cities, with the calculation method that country follows.
- **Default city Buraydah (Al-Qassim).** Or search by name, pick from a region, country, province, city list (80+ Saudi cities), or enter latitude and longitude.
- **10 calculation methods**, including Umm al-Qura (the default), with Asr (Shafi'i or Hanafi), high-latitude rules and per-prayer minute adjustments.
- **Arabic (right-to-left) and English** interface, switchable in the settings or following the system.
- **Optional seconds** in the countdown, on the bar and in the widget.
- **A day and night look.** From Fajr to Maghrib the widget shows a golden sky and the sun on an arc from Fajr to Isha. From Maghrib to Fajr it turns violet, with stars and the moon.
- **The bar changes with the moment:** gold by day, violet at night, amber under the reminder time, and an "Adhan now" chip for five minutes after each prayer begins. Three styles: Countdown, Time and Compact.
- **Windows notifications:** a reminder before the prayer (5 to 30 minutes, your choice) with an "I'll get ready" button, and a notice when the prayer time begins. Both can be turned off, or silenced.
- **Ramadan Isha** follows the published Umm al-Qura tables (90 minutes after Maghrib). An option switches it to 120 minutes.
- 12 or 24 hour clock, Hijri date, a hover card with the whole day. Light and dark Fenn themes are both supported.

<p align="center">
  <img src="docs/images/hover-card-en.png" alt="Hover card, day" width="300">
  &nbsp;
  <img src="docs/images/hover-card-night-en.png" alt="Hover card, night" width="300">
</p>

The item in each state:

<p align="center">
  <img src="docs/images/taskbar-states.png" alt="Taskbar item states" width="680">
</p>

## Settings

The settings follow the same look as the widget: four tabs (Location, Method, Alerts, Display), rounded cards, and the gold or violet accent of the moment.

<p align="center">
  <img src="docs/images/settings-location-en.png" alt="Location" width="220">
  <img src="docs/images/settings-method-en.png" alt="Method" width="220">
  <img src="docs/images/settings-alerts-en.png" alt="Alerts" width="220">
  <img src="docs/images/settings-display-en.png" alt="Display" width="220">
</p>

<details>
<summary>Arabic settings</summary>

<p align="center">
  <img src="docs/images/settings-location-ar.png" alt="الموقع" width="220">
  <img src="docs/images/settings-method-ar.png" alt="الطريقة" width="220">
  <img src="docs/images/settings-alerts-ar.png" alt="التنبيهات" width="220">
  <img src="docs/images/settings-display-ar.png" alt="العرض" width="220">
</p>

</details>

## Requirements

- Windows 10 or 11 and a Fenn version with taskbar plugins.
- **Python 3.8 or newer** on `PATH` (the plugin runs `python main.py`). There is nothing to `pip install`: it uses only the standard library.

## Install

From the marketplace, press **Install in Fenn**. Or by hand, in PowerShell:

```powershell
git clone https://github.com/iishkas/fenn-prayer-times.git "$env:APPDATA\Fenn\plugins\prayer-times"
```

Then turn on Fenn's taskbar. The item appears in it. Right-click the item for a quick menu (settings, bar shows time or countdown, 12 or 24 hour).

## What it sends, and where

**Almost nothing goes over the network.** Prayer times are computed on your PC from the sun's position, and the city list is built in. The plugin opens a connection in one case only: when you press **Detect my location**, Windows Location is off or has no fix, and so the plugin asks `https://ipwho.is` where your internet connection is. That is a single HTTPS request that carries no data of yours besides your IP address (which any website sees), and the answer (a city and its coordinates) is used on your PC. Search, the lists and typed coordinates never use the network. If you never press the button, no connection is made.

- **Detect my location** first asks Windows Location through a short-lived `powershell.exe` (reading the PC's own location service).
- Settings are saved in `FENN_DATA_DIR` (`%APPDATA%\Fenn\plugin-data\prayer-times`) as `settings.json`, with a small `notified.json` that remembers which reminders were already shown.
- Windows notifications are shown by starting a short-lived `powershell.exe` that displays a toast. The text holds only the prayer name, its time and your city name.

## Accuracy

Times are computed with NOAA solar equations and the angles of the chosen method, so they can differ by a minute or two from a printed timetable. Cities in the same region differ by a few minutes, so choose the one nearest to you. For Umm al-Qura, Isha is 90 minutes after Maghrib, as in the published tables.

## بالعربية

إضافة مواقيت الصلاة على شريط مهام Fenn: اسم الصلاة القادمة وتحتها الوقت المتبقي، وبالنقر عليها تظهر مواقيت اليوم والتاريخ الهجري والإعدادات، وبالتمرير فوقها بطاقة سريعة.

- المدينة الافتراضية بريدة (القصيم)، ويمكنك اختيار أي مدينة من القائمة (أكثر من 80 مدينة سعودية) أو إدخال الإحداثيات.
- 10 طرق حساب، أم القرى هي الافتراضية، مع المذهب في العصر وتعديل الدقائق لكل صلاة.
- واجهة عربية أو إنجليزية، وخيار عرض الثواني.
- تصميم نهاري ذهبي وليلي بنفسجي مع مشهد المسجد والشمس والقمر، وشريط يتحول للبرتقالي قبل الصلاة وإلى «حان الأذان» لخمس دقائق بعد دخولها، بثلاثة أنماط: عدّ تنازلي أو وقت أو مضغوط.
- إشعارات ويندوز قبل الصلاة بمدة تختارها (5 إلى 30 دقيقة) وعند دخول وقتها.
- **تحديد الموقع بضغطة واحدة**: زر «تحديد موقعي تلقائياً» يستخدم موقع ويندوز إن كان مفعّلاً، وإلا يسأل اتصالك بالإنترنت عن موقع تقريبي (طلب واحد، وفقط عند ضغط الزر). ويمكنك أيضاً البحث باسم المدينة.
- **لا تتصل الإضافة بالإنترنت إلا عند ضغط زر تحديد الموقع**: الحساب كله على جهازك.
- تتطلب Python 3.8 أو أحدث على الجهاز، ولا تحتاج تثبيت أي حزم.

## License

MIT. See [LICENSE](LICENSE). Made by SHKAS ([@iishkas](https://github.com/iishkas)).
