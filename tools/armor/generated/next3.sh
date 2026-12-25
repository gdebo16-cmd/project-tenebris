while pgrep -f "bash next.sh" >/dev/null; do sleep 3; done
bash /tmp/cf/all2.sh m3b_plain
