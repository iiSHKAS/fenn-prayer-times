# Prayer Times

**The next prayer and its countdown, always on your Windows taskbar.**

Hover for a quick look, click for the whole day. Works for any place on Earth, in English or Arabic, and the times are calculated on your PC.

<p align="center">
  <img src="docs/images/taskbar-en.png" alt="The taskbar item: next prayer, its time and the countdown" height="64">
</p>

---

## On the taskbar

The item shows the next prayer, its time, the countdown and a progress line. Its colour tells you where you are in the day:

| Look | Meaning |
| :--- | :--- |
| **Gold** with a sun | Daytime, from Fajr to Maghrib |
| **Violet** with a moon | Night, from Maghrib to Fajr |
| **Amber** | A prayer is close (10 minutes before by default) |
| **"Adhan now"** | A prayer has just begun (shown for 5 minutes) |

<p align="center">
  <img src="docs/images/taskbar-states.png" alt="Taskbar item by day, by night, in warning, at adhan time and compact" width="760">
</p>

You can show the **countdown** large, the **time** large, or a **compact** countdown only. **Right-click** the item to open the settings, change what it shows, switch between 12 and 24 hours, or refresh.

*"Adhan now" is a message on screen. The plugin does not play the adhan sound.*

## Hover card

Rest the pointer on the item:

- The **next prayer** and its time, with your city.
- The **time left**, and a bar from the last prayer to the next one.
- All **five prayers** of the day, with a check on the ones that have passed.

<p align="center">
  <img src="docs/images/hover-card-en.png" alt="The hover card by day" width="360">
  &nbsp;
  <img src="docs/images/hover-card-night-en.png" alt="The hover card by night" width="360">
</p>

## Panel

Click the item for the whole day:

- Today's date, in both the **Gregorian and Hijri** calendars.
- The **sun or moon** on its path between the prayers.
- The five prayers with their times, **sunrise**, and how many have passed.
- Buttons to **refresh** and open the **settings**.

<p align="center">
  <img src="docs/images/popup-en.png" alt="The panel by day" width="360">
  &nbsp;
  <img src="docs/images/popup-night-en.png" alt="The panel by night" width="360">
</p>

## Settings

### Location

The default is **Riyadh**. Change it in any of these ways:

- **Detect my location** with one button.
- **Search** for a city by name.
- **Browse** by region, country and city (143 cities in 44 countries are built in).
- Enter **coordinates** and a time zone for any other place.

Picking a built-in city also selects the calculation method usually followed in its country.

<p align="center">
  <img src="docs/images/settings-location-en.png" alt="Location settings" width="380">
</p>

### Method

- **10 calculation methods:** Umm al-Qura, Muslim World League, Egyptian, Karachi, ISNA, Kuwait, Qatar, Dubai, Singapore and Turkey.
- **Asr:** standard (Shafi'i, Maliki, Hanbali) or Hanafi.
- **Ramadan:** with Umm al-Qura, Isha can be 2 hours after Maghrib.
- **Fine tuning:** move any prayer by up to 10 minutes either way.
- **Far from the equator:** extra rules appear for places at 45° latitude and beyond.

<p align="center">
  <img src="docs/images/settings-method-en.png" alt="Method settings" width="380">
</p>

### Alerts

- A **Windows notification before** each prayer: 5, 10, 15, 20 or 30 minutes, or off. The default is 15.
- Another **when the prayer begins**.
- **Silent** notifications if you prefer.
- **English or Arabic** wording.
- A **test** button to see how it looks.

Further down you can turn the amber warning on or off, change when it starts, and have the panel **open by itself** before a prayer. Notifications are sent while Fenn is running.

<p align="center">
  <img src="docs/images/settings-alerts-en.png" alt="Alert settings" width="380">
</p>

### Display

- Choose what the taskbar item shows, with a **live preview**.
- Show **seconds** in the countdown.
- Use a **12 or 24 hour** clock.
- Pick the **language:** same as Windows, English, or Arabic (right to left).

<p align="center">
  <img src="docs/images/settings-display-en.png" alt="Display settings" width="380">
</p>

## Requirements

- **Windows**
- **[Fenn](https://fenn.click)**
- **Python 3** that runs as `python` (tick *Add Python to PATH* when you install it). No extra packages.

## Accuracy

Prayer times are calculated, not downloaded. Please compare them with your local mosque or official timetable, and use fine tuning if they differ. The Hijri date can differ by a day from the announced one.

## Privacy

**Offline by default.** The internet is used only when you press **Detect my location** and Windows Location cannot answer. The plugin then asks [ipwho.is](https://ipwho.is) for an approximate place. That service sees your IP address, as any website does.

**On your PC** the plugin:

- Saves your settings in its own data folder.
- Uses PowerShell to send notifications and to ask Windows for your location.
- Adds the name "Prayer Times" under your user's registry key, so notifications carry that name.

No accounts, no analytics.

---

[MIT License](LICENSE) · Made by **SHKAS** ([@iishkas](https://github.com/iishkas))

*The settings pictures are screenshots of the plugin. The other pictures are rendered from its design. The location shown in them is a sample.*
