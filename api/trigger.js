export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).end();
  const { GH_TOKEN, GH_OWNER, GH_REPO } = process.env;
  const r = await fetch(
    `https://api.github.com/repos/${GH_OWNER}/${GH_REPO}/actions/workflows/run.yml/dispatches`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${GH_TOKEN}`,
        Accept: "application/vnd.github+json",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ ref: "main" }),
    }
  );
  if (!r.ok) return res.status(500).json({ error: await r.text() });
  res.json({ ok: true });
}
