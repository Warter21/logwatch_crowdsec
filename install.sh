#!/bin/sh
set -eu

[ "$(id -u)" -eq 0 ] || { echo "Run as root." >&2; exit 1; }
command -v logwatch >/dev/null 2>&1 || { echo "Logwatch is not installed." >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is not installed." >&2; exit 1; }
command -v cscli >/dev/null 2>&1 || [ -x /usr/bin/cscli ] || { echo "cscli is not installed." >&2; exit 1; }

# work from the package directory, wherever the script is started from
cd "$(dirname "$0")"

install -d -m 0755 /etc/logwatch/scripts/services /etc/logwatch/conf/services
install -m 0755 scripts/services/crowdsec /etc/logwatch/scripts/services/crowdsec

# The service conf holds your section switches, so it is only replaced when it
# is missing or still exactly the file of an earlier version (1.0 - 1.2).
conf=/etc/logwatch/conf/services/crowdsec.conf
earlier="d88bc35a628fd9dfc61f648b12f24e5c04dc3a525d12a117bc8c823b3e0bde9c 0de236e0b7cf1c4ece5de93d24a51fff6a17376dffbef0cf038657d7c564ac2b 93f1714370bb957d58ac1318fe4c03f46f7fdcc3cefc8f53f17b0687a6092bc8"

if [ ! -f "$conf" ]; then
    install -m 0644 conf/services/crowdsec.conf "$conf"
elif ! cmp -s conf/services/crowdsec.conf "$conf"; then
    sum=$(sha256sum "$conf" | cut -d' ' -f1)
    case " $earlier " in
        *" $sum "*)
            install -m 0644 conf/services/crowdsec.conf "$conf"
            echo "Updated $conf (it was an unmodified earlier version)."
            ;;
        *)
            install -m 0644 conf/services/crowdsec.conf "$conf.new"
            echo "Kept your modified $conf."
            echo "The new defaults, with the section switches, are in $conf.new: copy over what you need."
            ;;
    esac
fi

# Version 1.0 also installed a logfile group. The service no longer uses one,
# so remove that file, but only if it is still exactly the one we installed.
legacy=/etc/logwatch/conf/logfiles/crowdsec.conf
if [ -f "$legacy" ] && [ "$(tr -d ' \t\r\n' < "$legacy")" = 'LogFile=crowdsec.logArchive=crowdsec.log.*Archive=crowdsec.log-*' ]; then
    rm -f "$legacy"
    echo "Removed the unused logfile group installed by version 1.0."
fi

printf '%s\n' "Installed. Test with:" "  logwatch --service crowdsec --range yesterday --output stdout --detail high"
