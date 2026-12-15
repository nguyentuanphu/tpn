// Voices for the two Reels with Azure neural speech (en-AU Natasha, vi-VN Hoài My), as marketing/source/voice10.mts.
// node voice.mts   (needs AZURE_SPEECH_KEY and AZURE_SPEECH_REGION; writes voice/<id>-<lang>.mp3 and voice/durations.json;
// a line already recorded is kept: delete its file to record it again)
import fs from 'fs';
import { execFileSync } from 'child_process';
import { REELS } from './lines.mts';
const DIR = new URL('./voice/', import.meta.url).pathname; fs.mkdirSync(DIR, { recursive: true });
const KEY = process.env.AZURE_SPEECH_KEY, REGION = process.env.AZURE_SPEECH_REGION;
if (!KEY || !REGION) throw new Error('AZURE_SPEECH_KEY / AZURE_SPEECH_REGION not set');
const VOICE = { en: ['en-AU', 'en-AU-NatashaNeural'], vi: ['vi-VN', 'vi-VN-HoaiMyNeural'] };
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const dur: Record<string, number> = {};
for (const R of Object.values(REELS)) for (const s of [...R.shots, R.end]) for (const [k, lang] of [[0, 'en'], [1, 'vi']] as [number, 'en' | 'vi'][]) {
  const f = `${DIR}${s.id}-${lang}.mp3`;
  if (!fs.existsSync(f)) {
    const [xl, v] = VOICE[lang], text = (s.speak || s.say)[k];
    // a warm, unhurried parent's voice
    const ssml = `<speak version="1.0" xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="${xl}"><voice name="${v}"><prosody rate="-6%">${esc(text)}</prosody></voice></speak>`;
    const r = await fetch(`https://${REGION}.tts.speech.microsoft.com/cognitiveservices/v1`, { method: 'POST', headers: { 'Ocp-Apim-Subscription-Key': KEY, 'Content-Type': 'application/ssml+xml', 'X-Microsoft-OutputFormat': 'audio-24khz-96kbitrate-mono-mp3', 'User-Agent': 'sparkle-valley-reels' }, body: ssml });
    if (!r.ok) throw new Error(`${s.id}-${lang}: ${r.status} ${await r.text()}`);
    fs.writeFileSync(f, Buffer.from(await r.arrayBuffer()));
  }
  dur[`${s.id}-${lang}`] = +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString().trim();
}
fs.writeFileSync(DIR + 'durations.json', JSON.stringify(dur, null, 1));
console.log(Object.entries(dur).map(([k, v]) => `${k} ${v.toFixed(2)}`).join('\n'));
