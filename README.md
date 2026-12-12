# CrowdSec Logwatch service

A local Logwatch service that adds a CrowdSec section to the regular daily report. It queries `cscli alerts list -o json`, filters alerts to the previous local calendar day, and summarizes scenarios, services, attackers, countries, attacking networks (ASN), CVEs, probed URL paths, IP/range decisions, and simulation versus enforced alerts. The ASN, CVE and probing sections are computed like the tables of the CrowdSec dashboard. It also shows the installed CrowdSec version and tells you when a newer CrowdSec release or newer hub items are available. Every part of the report can be switched off.

## Requirements

- CrowdSec Security Engine with `cscli` (the script uses the one on `PATH`, falling back to `/usr/bin/cscli`)
- Logwatch
- root execution, which is the normal mode for the daily Logwatch job
- Python 3
- Optional: outbound HTTPS to `version.crowdsec.net` for the new-release check (see Versions)

## Install

```bash
sudo ./install.sh
```

The installer can be started from any directory. It writes only to `/etc/logwatch`, preserving distribution-managed files under `/usr/share/logwatch`.

The service configuration `/etc/logwatch/conf/services/crowdsec.conf` holds your settings, so the installer never overwrites a file you changed. In that case it leaves yours alone and writes the new defaults next to it as `crowdsec.conf.new`. An unmodified file of an earlier version is simply updated. When upgrading from 1.0 the installer also removes the logfile group that 1.0 installed (only if it was not modified).

## Test

```bash
sudo logwatch --service crowdsec --range yesterday --output stdout --detail high
```

Test a specific date without waiting for the normal daily job:

```bash
sudo CROWDSEC_REPORT_DATE=2026-12-01   logwatch --service crowdsec --range yesterday --output stdout --detail high
```

The script intentionally uses `CROWDSEC_REPORT_DATE` for an explicit date. Its default is always the previous local calendar day, matching the normal daily `Range = yesterday` setup. Logwatch's arbitrary date-range parser is not passed to service scripts in a stable machine-readable form across distributions.

## Enable in the normal report

If your Logwatch configuration uses `Service = All`, no change should be needed. Otherwise add this to `/etc/logwatch/conf/logwatch.conf`:

```ini
Service = crowdsec
```

Be careful: multiple `Service` entries can change which other sections are included. Keep your existing service selections.

## Choose what the report shows

Each section has a switch in `/etc/logwatch/conf/services/crowdsec.conf`. Set it to `0` to hide the section (`1`, `yes`, `on` show it; `no`, `off` hide it). All sections are on by default.

| Switch | Section |
| --- | --- |
| `$show_versions` | The whole **Versions** block: installed version, newest release, hub updates |
| `$show_hub_updates` | Only the hub items line of the Versions block |
| `$show_summary` | **Summary**: alerts, events, unique sources, enforced / simulation alerts, IP / range decisions |
| `$show_scenarios` | **Alerts by scenario** |
| `$show_services` | **Alerts by service** |
| `$show_sources` | **Top source IPs/ranges** |
| `$show_countries` | **Source countries** |
| `$show_asn` | **Most active ASNs** |
| `$show_cves` | **Top CVEs** |
| `$show_probing` | **Top probing targets** |
| `$show_ranges` | **Range decisions** |

For example, to drop the country list and the range list:

```ini
$show_countries = 0
$show_ranges    = 0
```

Notes:

- Switches only hide things. The sections *Alerts by service*, *Source countries*, *Most active ASNs*, *Top CVEs*, *Top probing targets* and *Range decisions* are also left out automatically when there is nothing to show, for example when no alert carries a service, or when no range decision exists.
- Work that is not needed is skipped: with `$show_versions = 0` there is no version or hub query and no network lookup, and with all alert sections off `cscli alerts list` is not even called, so you can have a pure version watcher report.
- When there are no alerts for the day, the line "No CrowdSec alerts were recorded for this reporting period." is printed even if the summary is hidden.
- A switch can be overridden for a single run with an environment variable, which wins over the conf file: `sudo CROWDSEC_SHOW_COUNTRIES=1 logwatch --service crowdsec ...`

## What the ASN, CVE and probing sections show

- **Most active ASNs**: the network of the attacker, taken from the alert source (AS number and name, e.g. `AS64500 Example Net`). Alerts without ASN data are skipped.
- **Top CVEs**: CVE identifiers named in the scenarios that fired, for example `crowdsecurity/CVE-2021-41773`. Only CVE specific scenarios count.
- **Top probing targets**: the URL paths attackers requested, from the `http_path` value that HTTP scenarios record in the alert events. Scenarios for other logs (SSH and so on) record none, so this section stays empty when only those fired. Long paths are cut at 80 characters and non-printable characters are shown as `?`.

## Versions

The report starts with a short block:

```
Versions
--------
CrowdSec installed:  v1.8.2
CrowdSec latest:     v1.8.3
>>> UPDATE AVAILABLE: CrowdSec v1.8.2 -> v1.8.3
Hub items:           3 update(s) available
  crowdsecurity/ssh-bf (scenarios)  0.1 -> 1.1
  ...
```

- **Installed** comes from `cscli version`.
- **Latest** comes from `https://version.crowdsec.net/latest`, the same endpoint `cscli` uses for its "A new CrowdSec release is available" warning. The report runs once a day, so there is no caching. If the lookup fails, the report says so and carries on; set `$check_update = 0` to switch the lookup off (for example on an air-gapped host).
- **Hub items** with an available update are listed (up to `$report_top`). Their target version is read from the hub index (`/etc/crowdsec/hub/.index.json`); if that file cannot be read, only the installed version is shown. This reflects the state of the last `cscli hub update`, the report itself never changes anything, so keep your normal hub update cron or timer running.

## Other options

Set these in the same conf file (remove the leading `#` of the line), or as environment variables named `CROWDSEC_<NAME>`, for example `CROWDSEC_REPORT_TOP`:

| Option | Default | Meaning |
| --- | --- | --- |
| `$report_top` | `10` | Maximum rows per ranked section |
| `$check_update` | `1` | `0` = do not look up the newest CrowdSec release online |
| `$cscli` | `cscli` from `PATH`, else `/usr/bin/cscli` | Path of cscli |
| `$hub_index` | `/etc/crowdsec/hub/.index.json` | Hub index (change it if you moved `hub_dir`) |
| `$report_date` | previous day | Explicit report date `YYYY-MM-DD`; meant for tests via `CROWDSEC_REPORT_DATE`, do not set it permanently |

Logwatch turns every `$name = value` line of the service conf into an environment variable for the script and ignores upper/lower case in the name. Anything after a `#` is a comment, so values cannot contain `#`.

## Troubleshooting

### Report unavailable

Run:

```bash
sudo /usr/bin/cscli alerts list -l 0 -o json --color no
sudo /etc/logwatch/scripts/services/crowdsec
```

The plugin returns success with an error message rather than aborting the complete Logwatch email.

### A section is missing

Check the switches in `/etc/logwatch/conf/services/crowdsec.conf` first. Then see the notes above: *Alerts by service*, *Source countries*, *Most active ASNs*, *Top CVEs*, *Top probing targets* and *Range decisions* only appear when the day's alerts contain such data.

### Empty report

Check that CrowdSec has alerts and that their timestamps fall on the previous local calendar day:

```bash
sudo cscli alerts list
```

CrowdSec may retain only a limited alert history depending on Local API/database settings. The plugin cannot report alerts already expired or deleted from the local database.

### Permission errors

The normal daily Logwatch job runs as root. If testing as another account, that account may not be able to access the CrowdSec Local API credentials.

### Duplicate or unexpected counts

An alert can contain multiple decisions. The report counts alerts separately from IP/range decisions. Fail2ban may block a source before CrowdSec receives enough additional events; that affects detection volume but does not break the plugin.

## Removal

```bash
sudo rm -f /etc/logwatch/scripts/services/crowdsec   /etc/logwatch/conf/services/crowdsec.conf   /etc/logwatch/conf/services/crowdsec.conf.new
```

## Changes in 1.3

- **New sections** that were missing compared to the dashboard: *Most active ASNs*, *Top CVEs* and *Top probing targets*, each with its own switch (`$show_asn`, `$show_cves`, `$show_probing`).

## Changes in 1.2

- **Every section can be switched off** in `/etc/logwatch/conf/services/crowdsec.conf` (see "Choose what the report shows"). Work for hidden sections is skipped.
- The options (`report_top`, `check_update`, `cscli`, `hub_index`) can be set in that conf file too, not only as environment variables.
- The installer no longer overwrites a service conf you edited; it writes `crowdsec.conf.new` instead.

## Changes in 1.1

- **All alerts are counted.** `cscli alerts list` shows only 50 alerts unless told otherwise, so busy days were under-reported. The script now asks for all of them (`-l 0`).
- **Service and country sections work.** The country is in `source.cn` (not `country`), and `meta` is a list of key/value objects, with the service stored in the alert events. Both sections were always empty before.
- **The section no longer disappears.** The service is not tied to a logfile group any more (`LogFile = NONE`). With 1.0 Logwatch silently dropped the whole CrowdSec section whenever `/var/log/crowdsec.log` was missing or had no lines for the report day.
- **Version block** with new-release and hub-update notice.
- Day boundaries use real local midnights, so the days around a DST change (23 h / 25 h) are correct.
- Timeouts for every `cscli` call, no slow reverse DNS lookup for the host name, invalid `CROWDSEC_REPORT_TOP` falls back to the default, nanosecond and offset timestamps are parsed robustly.
- The "Unique targets" and "Top target IPs/ranges" labels now say sources, because they list the attacking addresses.
- The installer works from any directory and checks for Python 3.

## Design note

This is a custom local service, not an official CrowdSec or Logwatch plugin. It uses the supported `cscli` JSON output instead of parsing the human-readable CrowdSec log.
