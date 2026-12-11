export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  const token = process.env.GH_TOKEN;
  const owner = process.env.GH_OWNER || process.env.VERCEL_GIT_REPO_OWNER;
  const repo  = process.env.GH_REPO  || process.env.VERCEL_GIT_REPO_SLUG;
  if (!token || !owner || !repo) {
    return res.status(500).json({ error: "missing GH_TOKEN/GH_OWNER/GH_REPO env" });
  }
  const body = typeof req.body === "string" ? JSON.parse(req.body) : (req.body || {});
  const url    = (body.url || "").trim();
  const reason = (body.reason || "fake").trim();
  if (!url.startsWith("https://www.tiktok.com/")) {
    return res.status(400).json({ error: "invalid tiktok url" });
  }
  const r = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/actions/workflows/run.yml/dispatches`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        ref: "main",
        inputs: { only_url: url, report_reason: reason },
      }),
    }
  );
  if (!r.ok) return res.status(500).json({ error: await r.text() });
  res.json({ ok: true, owner, repo, url, reason });
}
