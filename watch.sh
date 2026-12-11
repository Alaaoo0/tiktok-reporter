#!/data/data/com.termux/files/usr/bin/bash
cd ~/tiktok-reporter
LAST_ID=""
echo "[watcher] online — waiting for commands from vercel..."
echo "[watcher] keep this screen open. to stop: ctrl+c"

while true; do
  git pull --quiet origin main 2>/dev/null

  if [ -f live_config.json ]; then
    NEW_ID=$(python -c "import json;print(json.load(open('live_config.json')).get('trigger_id',''))" 2>/dev/null)
    if [ -n "$NEW_ID" ] && [ "$NEW_ID" != "$LAST_ID" ]; then
      echo ""
      echo "[watcher] NEW COMMAND: $NEW_ID"
      
      export LIVE_URL=$(python -c "import json;print(json.load(open('live_config.json'))['live_url'])")
      export DURATION_MIN=$(python -c "import json;print(json.load(open('live_config.json'))['duration'])")
      export MAX_VIEWERS=$(python -c "import json;print(json.load(open('live_config.json'))['viewers'])")
      export TZ=$(python -c "import json;print(json.load(open('live_config.json'))['tz'])")
      export LANG_LOCALE=$(python -c "import json;print(json.load(open('live_config.json'))['lang'])")
      export GEO_LOCATION=$(python -c "import json;print(json.load(open('live_config.json'))['geo'])")
      
      echo "[watcher] url=$LIVE_URL viewers=$MAX_VIEWERS dur=$DURATION_MIN"
      python live_booster.py
      
      LAST_ID="$NEW_ID"
      echo "[watcher] done — back to waiting"
    fi
  fi
  sleep 15
done
