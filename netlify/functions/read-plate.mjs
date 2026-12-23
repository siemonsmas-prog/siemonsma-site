// Reads label photos for two Building Z pages: Asset Walk (site/walk/) and IT Install (site/install/).
// Needs BZ_READ_KEY (an Anthropic API key) in Netlify > Project configuration > Environment variables. Never put the key in this public repo.
// It uses its own name on purpose: Netlify's built-in AI Gateway would spend the credits that keep the whole site online.
import {createHash, timingSafeEqual} from "node:crypto";
const MODEL = "claude-opus-5-6", MAX_IMAGES = 4;
const orNull = t => ({anyOf: [t, {type: "null"}]}), text = orNull({type: "string"});
const WALK = {
  type: "object", additionalProperties: false, required: ["units", "answer", "retake"],
  properties: {
    units: {type: "array", items: {
      type: "object", additionalProperties: false, required: ["asset", "make", "model", "serial", "extra", "unsure"],
      properties: {asset: orNull({type: "integer"}), make: text, model: text, serial: text, extra: text, unsure: {type: "array", items: {type: "string", enum: ["make", "model", "serial", "extra"]}}}
    }},
    answer: text, retake: text
  }
};
const IT_KEYS = ["product", "serial", "mac", "cable", "port", "problem"];
const INSTALL = {type: "object", additionalProperties: false, required: ["kind", ...IT_KEYS], properties: {kind: {type: "string", enum: ["box", "back", "cable", "other"]}, ...Object.fromEntries(IT_KEYS.map(k => [k, text]))}};
// each page's team code opens only its own kind of reading; these are SHA-256 hashes, not the codes
const PAGES = [["3f8e437b9967359fda2de8158d80b6612d9d82c11e77d3a43df1a4439bac76d2", WALK], ["d2879d2999f36bb59fda207738a27ede54ed60eca32e2ee7387a1b075239a91b", INSTALL]].map(([h, schema]) => ({hash: Buffer.from(h, "hex"), schema}));
const say = (status, body) => new Response(JSON.stringify(body), {status, headers: {"content-type": "application/json", "cache-control": "no-store"}});

export default async req => {
  const key = (process.env.BZ_READ_KEY || "").trim();
  const sent = createHash("sha256").update(req.headers.get("x-walk-code") || "").digest();
  const page = PAGES.find(p => timingSafeEqual(sent, p.hash));
  if (!page) return say(403, {code: "locked"});
  if (req.method === "GET") return say(200, {on: !!key, max: MAX_IMAGES});
  if (req.method !== "POST") return say(405, {code: "method"});
  if (!key) return say(503, {code: "off"});

  let b; try { b = await req.json(); } catch { return say(400, {code: "bad_request"}); }
  const images = Array.isArray(b?.images) ? b.images : [];
  const pics = images.map(u => /^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$/.exec(String(u)));
  if (typeof b?.prompt !== "string" || !b.prompt || b.prompt.length > 12000 || !pics.length || pics.length > MAX_IMAGES || pics.some(p => !p)) return say(400, {code: "bad_request"});

  let r, j;
  try {
    r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST", signal: AbortSignal.timeout(54000),
      headers: {"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"},
      body: JSON.stringify({
        model: MODEL, max_tokens: 4000,
        messages: [{role: "user", content: [...pics.map(p => ({type: "image", source: {type: "base64", media_type: p[1], data: p[2]}})), {type: "text", text: b.prompt}]}],
        output_config: {format: {type: "json_schema", schema: page.schema}}
      })
    });
    j = await r.json();
  } catch (e) { console.error("read-plate", e?.name); return say(504, {code: "slow"}); }
  if (!r.ok) {
    const m = String(j?.error?.message || ""); console.error("read-plate", r.status, j?.error?.type, m.slice(0, 300));
    const code = r.status === 401 || r.status === 403 ? "bad_key" : /credit|billing|spend|usage limit/i.test(m) || r.status === 402 ? "no_credit" : r.status === 429 || r.status === 529 ? "rate_limited" : /image/i.test(m) ? "image_rejected" : "failed";
    return say(502, {code});
  }
  if (j.stop_reason === "refusal") return say(502, {code: "refused"});
  try { return say(200, JSON.parse(j.content.filter(c => c.type === "text").map(c => c.text).join(""))); } catch { return say(502, {code: "invalid_json"}); }
};
export const config = {path: "/api/read-plate", rateLimit: {windowLimit: 20, windowSize: 60, aggregateBy: ["ip", "domain"]}};
