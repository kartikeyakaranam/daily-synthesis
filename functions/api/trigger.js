export async function onRequestPost(context) {
  const { request, env } = context;

  let body;
  try {
    body = await request.json();
  } catch {
    return new Response(JSON.stringify({ error: "Invalid JSON body" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  const mode = body.mode;
  if (!["refresh", "search_more"].includes(mode)) {
    return new Response(JSON.stringify({ error: "Invalid mode" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  if (!env.GITHUB_PAT) {
    return new Response(JSON.stringify({ error: "Server GITHUB_PAT is not configured" }), {
      status: 500,
      headers: { "Content-Type": "application/json" },
    });
  }

  const ghResponse = await fetch(
    "https://api.github.com/repos/kartikeyakaranam/daily-synthesis/actions/workflows/daily_update.yml/dispatches",
    {
      method: "POST",
      headers: {
        "Accept": "application/vnd.github+json",
        "Authorization": `Bearer ${env.GITHUB_PAT}`,
        "User-Agent": "Daily-Synthesis-Pages-Function",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ ref: "main", inputs: { mode } }),
    }
  );

  if (!ghResponse.ok) {
    const errText = await ghResponse.text();
    return new Response(JSON.stringify({ error: errText }), {
      status: ghResponse.status,
      headers: { "Content-Type": "application/json" },
    });
  }

  return new Response(JSON.stringify({ ok: true, mode }), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}
