// Video A "The valley gets ready for Christmas": records the footage, frame by frame (30 fps, 1080 x 1920).
//   node rec-a.mts world <framesdir> [ids]  the four valley shots (no words on screen, so made once for both languages)
//   node rec-a.mts table <en|vi> <framesdir> the festival table (a Christmas cookie) and Pass the Parcel, in one language
// The device's date is Christmas Day 2026, 17:35 (the evening light show is on: 17:30 when an under-5 plays, as here), so the game decorates Aussie Corner,
// Town, Sydney and Sài Gòn as on the day. The table uses the grown-ups' festival preview (?festival=christmas), the
// same as Sparkle Studio's Preview button, which takes the child to the table.
import { film, worldOnly, quietUi, tidy, sky, cine, walkTo, placeAt, until, FPS } from './reel.mts';
import { REELS } from './lines.mts';
const [what, a2, a3, ...only] = process.argv.slice(2);
const want = (id: string) => what !== 'world' || !only.length && !a3 || [a3, ...only].includes(id);
const SEC = Object.fromEntries(REELS.a.shots.map(s => [s.id, s.sec]));
const T = (id: string) => SEC[id] + 0.1;
const AT = [2026, 11, 25, 17, 35];

if (what === 'world') {
  const rec = await film({ dir: a2, lang: 'en', at: AT });
  const page = rec.page;
  await worldOnly(page, true);
  await rec.start();
  // a shot: the child walks from -> to while the camera glides from cam0 to cam1, looking at look ([x, z, height])
  const shot = async (id: string, t: number | null, hero: number[], to: number[], cam0: number[], cam1: number[], look: number[]) => {
    await sky(page, t); await tidy(page);
    await placeAt(rec, hero[0], hero[1], to[0], to[1]);
    await cine(page, { type: 'dolly', from: cam0, to: cam0, look, dur: 1 });
    await rec.skip(1.5); await page.waitForTimeout(4000); await rec.skip(1.5); await tidy(page);
    await placeAt(rec, hero[0], hero[1], to[0], to[1]);
    await cine(page, { type: 'dolly', from: cam0, to: cam1, look, dur: T(id) });
    rec.shot(id); await walkTo(rec, to[0], to[1], T(id), false);
  };
  // Aussie Corner in the summer sun: the child walks past the presents and garlands towards the festival table
  if (want('A1')) await shot('A1', null, [-94, -44], [-101, -58], [-86, -37, 8], [-89, -41, 6.5], [-103, -60, 2]);
  // Sài Gòn at sunset: down the brick street to the cathedral, under the Christmas bunting
  if (want('A2')) await shot('A2', 0.785, [153, 139], [153, 156], [153, 130, 3.6], [153, 135.5, 3.3], [154, 160, 3]);
  // Sydney in sunshine: the Harbour Bridge and the harbour side
  if (want('A3')) await shot('A3', null, [-93, 30], [-88, 20], [-96, 43, 8], [-92, 37, 7.2], [-85, 15, 3]);
  // the evening light show over Aussie Corner (on the day, from 18:30): lights rise over the square at dusk
  if (want('A5')) {
  await sky(page, 0.785); await tidy(page); await placeAt(rec, -97, -50, -100, -63);
  await cine(page, { type: 'dolly', from: [-84, -40, 10], to: [-87, -44, 9], look: [-100, -64, 4], dur: T('A5') });
  await rec.skip(3); await page.waitForTimeout(3000); await rec.skip(3); await tidy(page);
  await cine(page, { type: 'dolly', from: [-84, -40, 10], to: [-87, -44, 9], look: [-100, -64, 4], dur: T('A5') });
  rec.shot('A5'); await rec.hold(T('A5'));
  }
  console.log('errors', rec.errors.slice(0, 5));
  await rec.close();
} else if (what === 'table') {
  const lang = a2, dir = a3;
  const rec = await film({ dir, lang, at: AT, url: 'http://localhost:8765/?festival=christmas' });
  const page = rec.page;
  // the preview starts by itself 1.8 s after play begins: let it land the child at the table, then start it again on the
  // film's clock
  await page.waitForTimeout(8000); await tidy(page);
  await quietUi(page);
  await rec.start();
  await page.evaluate(() => { const G = (window as any).__sv; G._festPreviewed = false; G.festivals.visit(0, 'christmas'); });
  await until(rec, `!!document.querySelector('.dialog[data-festival-owner]:not(.out)')`, 40);
  await rec.skip(1.0);
  // the first line (Merry Christmas! ... summer ... beach) is tapped on unseen; the film starts on the cookie line
  await page.evaluate(() => (document.querySelector('.dialog[data-festival-owner]:not(.out)') as HTMLElement).click());
  await rec.skip(0.3);
  rec.shot('A4a'); await rec.hold(2.0);
  const box = await page.evaluate(() => { const r = document.querySelector('.dialog[data-festival-owner]:not(.out)')!.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
  await rec.tapAt(box[0], box[1]);
  await rec.hold(1.2);
  // the present card closes; "Shall we play a festival game?" In v1.08 the table's game for Christmas is Trim the
  // Christmas Tree (js/content/festgames108b.ts), so Later is tapped (unseen) and Pass the Parcel, the Christmas game
  // the brief names (js/content/festcal.ts), is opened from the games
  await until(rec, `!!document.querySelector('.dialog[data-festival-owner]:not(.out) .dch')`, 8);
  await page.evaluate(() => { const b = document.querySelectorAll('.dialog[data-festival-owner]:not(.out) .dch'); if (b.length) (b[b.length - 1] as HTMLElement).click(); });
  await rec.skip(0.5); await tidy(page);
  await page.evaluate(() => { void (window as any).__sv.playGame(0, 'parcel', 'replay'); });   // (not awaited: it ends when the game does)
  await until(rec, `!!document.querySelector('.gl .parcel')`, 40);
  await rec.skip(1.2);
  rec.shot('A4b'); await rec.hold(2.9);
  console.log('errors', rec.errors.slice(0, 5));
  await rec.close();
}
void FPS;
