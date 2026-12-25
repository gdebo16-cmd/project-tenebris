cd /tmp/cf; for x in "$@"; do echo ${x%%:*} ${x##*:}; done | xargs -P 3 -L 1 bash one.sh; echo ALL
