#!/bin/sh
# Gate + launch for the hourly hilal-monitoring agent (globalhilal-hilal-agent).
# The timer fires every hour; this exits instantly outside the observation
# window (eve of Hijri day 29/30, WIB) so no model run is paid for. Set
# HILAL_AGENT_FORCE=1 to bypass the gate (manual smoke tests only).
set -eu
cd "$(dirname "$0")"
export PATH="/opt/globalhilal-agent:$HOME/.opencode/bin:$PATH"

if [ "${HILAL_AGENT_FORCE:-0}" != "1" ]; then
  OPEN=$(hilalctl status | python3 -c \
    "import json,sys;print('open' if json.load(sys.stdin)['window']['open'] else 'closed')")
  if [ "$OPEN" != "open" ]; then
    exit 0
  fi
fi

exec opencode run --standalone --agent hilal "Mulai pemantauan rukyat hilal jam ini: jalankan hilalctl status, cari pengumuman rukyat terbaru dari sumber resmi, dan seed hanya bila kriteria di instruksi agent-mu terpenuhi. Bila belum ada pengumuman yang cukup, jangan menulis apa pun — cukup laporkan status pemantauan."
