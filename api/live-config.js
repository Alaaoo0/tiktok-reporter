export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  const token = process.env.GH_TOKEN;
  const owner = process.env.GH_OWNER || process.env.VERCEL_GIT_REPO_OWNER;
  const repo  = process.env.GH_REPO  || process.env.VERCEL_GIT_REPO_SLUG;
  if (!token || !owner || !repo) {
    return res.status(500).json({ error: "missing GH_TOKEN/GH_OWNER/GH_REPO env" });
  }
  const body = typeof req.body === "string" ? JSON.parse(req.body) : (req.body || {});
  const { live_url, duration, viewers, tz, lang, geo } = body;
  
  // Accept short URLs (vt.tiktok.com) and full URLs
  if (!live_url || !live_url.includes("tiktok.com")) {
    return res.status(400).json({ error: "invalid tiktok url" });
  }
  
  // Cap viewers at 7 to prevent device crash
  let v = parseInt(viewers) || 3;
  if (v > 7) v = 7;

  const config = {
    live_url: live_url.trim(),
    duration:  parseInt(duration) || 30,
    viewers:   v,
    tz:        tz   || "Asia/Beirut",
    lang:      lang || "ar-LB",
    geo:       geo  || "33.8938,35.5018",
    trigger_id: Math.random().toString(36).slice(2),
    updated_at: new Date().toISOString(),
  };
  const encoded = Buffer.from(JSON.stringify(config, null, 2)).toString("base64");
  const path = "live_config.json";

  const getRes = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/contents/${path}`,
    { headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json" } }
  );
  let sha = null;
  if (getRes.ok) { const c = await getRes.json(); sha = c.sha; }

  const putRes = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/contents/${path}`,
    {
      method: "PUT",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: `live config ${config.trigger_id}`,
        content: encoded,
        sha: sha || undefined,
      }),
    }
  );
  if (!putRes.ok) return res.status(500).json({ error: await putRes.text() });
  res.json({ ok: true, config });
}
