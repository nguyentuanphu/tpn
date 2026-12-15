// Words additions (owner, 23 Oct 2026 AEDT):
// Which Group, Story in Order, Guess What I Am, Action Words, and Position (In, On, Under).
import { register, untilRight } from './frame.js';
import { T } from '../i18n.js';
import { pic } from '../art.js';
import { el, wait } from '../util.js';

// (owner, 29 Oct 2026 AEDT audit) the right answer always stood first, then second, then third: choices are mixed now
const mix = <V,>(list: V[]): V[] => [...list].sort(() => Math.random() - .5);
// (owner, 1 Nov 2026 AEDT: "the levels often look the same") the value for the chosen level: Easy, Medium, Hard, Talent
// (Talent defaults to Hard); under-5s always get the Easy value
const lv = <V,>(api, e: V, m: V, h: V, t: V = h): V => { const v = api.little ? e : [e, m, h, t][api.smart || 0] ?? e; api.lvNote?.([e, m, h, t], v); return v; };
// (levels) Talent: answers show their word only, without the picture in front of it
const bare = (api, s: string) => api.talent ? s.replace(/^\S+ /u, '') : s;
let styled = false;
function style() {
  if (styled) return; styled = true;
  document.head.appendChild(el('style', '', `
.w2-board { display: flex; flex-direction: column; align-items: center; gap: 14px; padding: 12px; margin: 0 auto; max-width: 96vw; }
.w2-stage { position: relative; width: min(360px, 86vw); min-height: 0; background: #fffdf6; border-radius: 20px; box-shadow: 0 4px 16px rgba(40, 30, 60, .14); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; padding: 14px; }
.w2-controls { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; max-width: min(560px, 94vw); }
.w2-btn { min-width: 64px; min-height: 64px; padding: 8px 16px; border-radius: 999px; border: 2px solid #3b2a4f; background: #fff; box-shadow: 0 3px 0 rgba(59, 42, 79, .2); font: 800 17px var(--font, sans-serif); color: #3b2a4f; cursor: pointer; display: inline-flex; align-items: center; gap: 8px; touch-action: manipulation; }
.w2-scene { position: relative; width: 150px; height: 150px; flex: none; }
.w2-thing { position: absolute; left: 0; right: 0; bottom: 36px; display: flex; justify-content: center; font-size: 84px; line-height: 1; }
.w2-animal { position: absolute; left: 50%; transform: translateX(-50%); font-size: 40px; line-height: 1; }
.w2-on { top: -6px; }
.w2-in { bottom: 50px; z-index: 1; }
.w2-under { bottom: 0; font-size: 32px; }
.w2-btn:active { transform: translateY(2px); box-shadow: 0 1px 0 rgba(59, 42, 79, .2); }
@media (orientation: landscape) and (max-height: 520px) {
  .w2-board { flex-direction: row; flex-wrap: nowrap; justify-content: center; gap: 14px; padding: 4px; }
  .w2-stage { width: min(290px, 42vw); padding: 10px 12px; }
  .w2-controls { max-width: min(460px, 50vw); gap: 8px; }
  .w2-scene { transform: scale(.86); margin: -10px 0; }
}
`));
}

// 1. Which Group?
register({
  id: 'whichgroup', icon: '🧺',
  name: () => T('Which Group?', 'Thuộc Nhóm Nào?'),
  async run(api) {
    style();
    api.say('Which group does it belong to?', 'Nó thuộc nhóm nào?');
    // (levels) more things to sort from Medium (3, 4, 5, 6) and more groups to choose from on Hard (4) and Talent (5)
    const rounds = lv(api, 3, 4, 5, 6), many = lv(api, 3, 3, 4, 5);
    api.dots(rounds, 0);
    const wrap = el('div', 'w2-board'); api.stage.appendChild(wrap);
    const stage = el('div', 'w2-stage'); wrap.appendChild(stage);
    const controls = el('div', 'w2-controls'); wrap.appendChild(controls);
    const G = { fruit: ['Fruits', 'Trái cây'], animal: ['Animals', 'Con vật'], vehicle: ['Vehicles', 'Xe cộ'], clothes: ['Clothes', 'Quần áo'], toys: ['Toys', 'Đồ chơi'], food: ['Food', 'Thức ăn'] };
    const more = [{ item: '🍇', group: 'fruit' }, { item: '🚌', group: 'vehicle' }, { item: '🐘', group: 'animal' }];
    const questions = [
      { item: '🍌', correct: 0, choices: [['Fruits', 'Trái cây'], ['Animals', 'Con vật'], ['Vehicles', 'Xe cộ']] },
      { item: '🐕', correct: 1, choices: [['Clothes', 'Quần áo'], ['Animals', 'Con vật'], ['Fruits', 'Trái cây']] },
      { item: '🚗', correct: 2, choices: [['Toys', 'Đồ chơi'], ['Food', 'Thức ăn'], ['Vehicles', 'Xe cộ']] },
      ...more.map(m => ({ item: m.item, correct: 0, choices: [G[m.group]] }))
    ].slice(0, rounds);
    // fruit is food too, so Food is never offered for a fruit
    for (const q of questions) {
      const right = q.choices[q.correct], clash = right[0] === 'Fruits' ? ['Food'] : [];
      const rest = mix(Object.values(G).filter(g => !clash.includes(g[0]) && !q.choices.some(c => c[0] === g[0])));
      while (q.choices.length < many && rest.length) q.choices.push(rest.pop());
    }

    let current = 0;
    while (current < rounds) {
      stage.innerHTML = '';
      controls.innerHTML = '';
      const icon = el('div', '', pic(questions[current].item));
      icon.style.fontSize = '80px';
      stage.appendChild(icon);

      const btns = questions[current].choices.map((c, idx) => {
        const b = el('button', 'w2-btn', `<span>${T(c[0], c[1])}</span>`);
        b.dataset.idx = String(idx);
        return b;
      });
      mix(btns).forEach(b => controls.appendChild(b));

      const target = btns[questions[current].correct];
      api.plan(() => target, { maxActions: 4 });
      const clicked = await untilRight(api, btns, e => e === target);
      if (!clicked || api.closed) return;
      api.sfx.ding();
      current++;
      api.dots(rounds, current);
      await wait(300);
    }
    api.say('You know all the groups so well!', 'Bé phân biệt các nhóm đồ vật thật giỏi!');
    await wait(1200);
    return api.win({ title: T('Great Grouping!', 'Phân Loại Thật Chuẩn!') });
  }
});

// 2. Story in Order
register({
  id: 'storyorder', icon: '📖',
  name: () => T('Story in Order', 'Xếp Tranh Kể Chuyện'),
  async run(api) {
    style();
    api.say('Put the plant story in order: seed, sprout, flower, fruit!',
      'Xếp tranh hạt giống lớn lên: gieo hạt, nảy mầm, nở hoa, ra quả!');
    api.dots(4, 0);
    const wrap = el('div', 'w2-board'); api.stage.appendChild(wrap);
    const stage = el('div', 'w2-stage'); wrap.appendChild(stage);
    const plant = el('div', '', pic('🌱')); plant.style.fontSize = '80px'; stage.appendChild(plant);

    const steps = [
      { icon: '🫘', name: ['Seed', 'Gieo hạt'] },
      { icon: '🌱', name: ['Sprout', 'Nảy mầm'] },
      { icon: '🌸', name: ['Flower', 'Nở hoa'] },
      { icon: '🍎', name: ['Fruit', 'Ra quả'] }
    ];

    // (levels) Medium: a card that is not part of the story; Hard two; Talent two and the cards have no words
    const strays = [{ icon: '🚗', name: ['Car', 'Chiếc xe'] }, { icon: '👟', name: ['Shoe', 'Đôi giày'] }].slice(0, lv(api, 0, 1, 2, 2));
    api.stage.dataset.lv = [strays.length, api.talent ? 0 : 1].join(',');   // (v1.07 levels) cards not in the story, words on cards
    const controls = el('div', 'w2-controls'); wrap.appendChild(controls);
    const btns = [...steps, ...strays].map((s, idx) => {
      const b = el('button', 'w2-btn', `${pic(s.icon)} ${api.talent ? '' : `<span>${T(s.name[0], s.name[1])}</span>`}`);
      if (api.talent) b.setAttribute('aria-label', T(s.name[0], s.name[1]));
      b.dataset.step = String(idx);
      return b;
    });
    // (owner, 29 Oct 2026 AEDT audit) the cards were numbered 1 to 4 in order, so the answer was written on them
    mix(btns).forEach(b => controls.appendChild(b));

    let current = 0;
    while (current < 4) {
      const target = btns[current];
      api.plan(() => target, { maxActions: 5 });
      const clicked = await untilRight(api, btns, e => e === target);
      if (!clicked || api.closed) return;
      target.disabled = true;
      plant.innerHTML = pic(steps[current].icon);
      api.sfx.pop(current);
      current++;
      api.dots(4, current);
      await wait(300);
    }
    api.say('The seed grew into sweet, delicious fruit!', 'Hạt mầm đã lớn lên thành quả ngọt ngào rồi!');
    await wait(1200);
    return api.win({ title: T('Story in Order!', 'Kể Chuyện Đúng Thứ Tự!') });
  }
});

// 3. Guess What I Am
register({
  id: 'guesswhat', icon: '❓',
  name: () => T('Guess What I Am', 'Đoán Xem Tôi Là Gì'),
  async run(api) {
    style();
    const rounds = 3;
    api.dots(rounds, 0);
    const wrap = el('div', 'w2-board'); api.stage.appendChild(wrap);
    const stage = el('div', 'w2-stage'); wrap.appendChild(stage);
    const controls = el('div', 'w2-controls'); wrap.appendChild(controls);

    // (levels) more animals to choose from: 3 on Easy, 4 Medium, 5 Hard, 6 Talent (Talent: words only); the extra ones are the
    // other riddles' animals, so they never fit the clue
    const many = lv(api, 3, 4, 5, 6);
    api.stage.dataset.lv = [rounds, many, api.talent ? 0 : 1].join(',');   // (v1.07 levels) rounds, animals, pictures on them
    const riddles = [
      { text: ['I have long ears and love carrots.', 'Đôi tai dài, thích ăn cà rốt.'], answer: 0, options: [['🐰 Rabbit', '🐰 Chú thỏ'], ['🐸 Frog', '🐸 Chú cóc'], ['🐱 Cat', '🐱 Chú mèo']] },
      { text: ['I give fresh milk and say moo.', 'Cho sữa ngọt và kêu moo moo.'], answer: 1, options: [['🐶 Dog', '🐶 Cún con'], ['🐮 Cow', '🐮 Bò sữa'], ['🐔 Hen', '🐔 Gà mái']] },
      { text: ['I swim in the water and have colorful scales.', 'Bơi dưới nước, có vảy nhiều màu.'], answer: 2, options: [['🐻 Bear', '🐻 Gấu trúc'], ['🦆 Duck', '🦆 Vịt bầu'], ['🐟 Fish', '🐟 Cá vàng']] }
    ];
    const first = riddles.map(r => r.options.slice());
    riddles.forEach((r, i) => { const extra = mix(first.filter((_, j) => j !== i).flat()); while (r.options.length < many && extra.length) r.options.push(extra.pop()); });

    let current = 0;
    while (current < rounds) {
      stage.innerHTML = '';
      controls.innerHTML = '';
      api.say(riddles[current].text[0] + ' Who am I?', riddles[current].text[1] + ' Tôi là ai?');
      const prompt = el('div', '', T(riddles[current].text[0], riddles[current].text[1]));
      prompt.style.cssText = 'font:800 20px var(--font, sans-serif);color:#3b2a4f;text-align:center;padding:10px;';
      stage.appendChild(prompt);

      const btns = riddles[current].options.map((opt, idx) => {
        const b = el('button', 'w2-btn', `<span>${bare(api, T(opt[0], opt[1]))}</span>`);
        b.dataset.idx = String(idx);
        return b;
      });
      mix(btns).forEach(b => controls.appendChild(b));

      const target = btns[riddles[current].answer];
      api.plan(() => target, { maxActions: 4 });
      const clicked = await untilRight(api, btns, e => e === target);
      if (!clicked || api.closed) return;
      api.sfx.ding();
      current++;
      api.dots(rounds, current);
      await wait(300);
    }
    api.say('You solved every riddle! Sharp and clever thinker!', 'Con đoán trúng hết các câu đố rồi! Thật thông minh!');
    await wait(1200);
    return api.win({ title: T('Riddle Solver!', 'Đoán Đố Tài Tình!') });
  }
});

// 4. Action Words
register({
  id: 'actions', icon: '🏃',
  name: () => T('Action Words', 'Từ Chỉ Hoạt Động'),
  async run(api) {
    style();
    api.say('Which word is an action you can do?',
      'Từ nào là từ chỉ hoạt động bé có thể làm?');
    const rounds = 3;
    api.dots(rounds, 0);
    const wrap = el('div', 'w2-board'); api.stage.appendChild(wrap);
    const stage = el('div', 'w2-stage'); wrap.appendChild(stage);
    const controls = el('div', 'w2-controls'); wrap.appendChild(controls);

    // (levels) more words to choose from: 3 on Easy, 4 Medium, 5 Hard and Talent (Talent: words only, no pictures); the extra
    // ones are the things from the other rounds
    const many = lv(api, 3, 4, 5, 5);
    api.stage.dataset.lv = [rounds, many, api.talent ? 0 : 1].join(',');   // (v1.07 levels) rounds, words, pictures on them
    const sets = [
      { action: 0, choices: [['🏃 Run', '🏃 Chạy'], ['🪑 Chair', '🪑 Cái ghế'], ['🌳 Tree', '🌳 Cái cây']] },
      { action: 1, choices: [['🍎 Apple', '🍎 Quả táo'], ['🏊 Swim', '🏊 Bơi'], ['🏠 House', '🏠 Ngôi nhà']] },
      { action: 2, choices: [['👟 Shoe', '👟 Đôi giày'], ['🚗 Car', '🚗 Chiếc xe'], ['💃 Dance', '💃 Múa']] }
    ];
    const first = sets.map(o => o.choices.filter((_, k) => k !== o.action));
    sets.forEach((st, i) => { const extra = mix(first.filter((_, j) => j !== i).flat()); while (st.choices.length < many && extra.length) st.choices.push(extra.pop()); });

    let current = 0;
    while (current < rounds) {
      stage.innerHTML = '';
      controls.innerHTML = '';
      const prompt = el('div', '', T('Find the action!', 'Tìm hành động nào!'));
      prompt.style.cssText = 'font:800 20px var(--font, sans-serif);color:#3b2a4f;text-align:center;padding:10px;';
      stage.appendChild(prompt);

      const btns = sets[current].choices.map((c, idx) => {
        const b = el('button', 'w2-btn', `<span>${bare(api, T(c[0], c[1]))}</span>`);
        b.dataset.idx = String(idx);
        return b;
      });
      mix(btns).forEach(b => controls.appendChild(b));
      const target = btns[sets[current].action];
      api.plan(() => target, { maxActions: 4 });
      const clicked = await untilRight(api, btns, e => e === target);
      if (!clicked || api.closed) return;
      api.sfx.pop(current);
      current++;
      api.dots(rounds, current);
      await wait(300);
    }
    api.say('Run, swim, and dance! Active and strong!', 'Chạy, bơi rồi múa! Bé thật khỏe mạnh và hoạt bát!');
    await wait(1200);
    return api.win({ title: T('Action Master!', 'Từ Hoạt Động!') });
  }
});

// 5. In, On, Under
register({
  id: 'position', icon: '📦',
  name: () => T('In, On, Under', 'Trong, Trên, Dưới'),
  async run(api) {
    style();
    api.say('Where is the kitten: in the box, on the table, or under the bed?',
      'Mèo con ở đâu: trong hộp, trên bàn, hay dưới gầm giường?');
    const rounds = lv(api, 3, 4, 5, 5);   // (levels) more rounds from Medium; Talent: the in, on and under buttons change places each round
    api.dots(rounds, 0);
    api.stage.dataset.lv = [rounds, api.talent ? 'mixed' : 'fixed'].join(',');   // (v1.07 levels) rounds, button order
    const wrap = el('div', 'w2-board'); api.stage.appendChild(wrap);
    const stage = el('div', 'w2-stage'); wrap.appendChild(stage);
    const controls = el('div', 'w2-controls'); wrap.appendChild(controls);
    // (owner, 29 Oct 2026 AEDT audit) the question said the answer ("The cat is IN the box"): now a picture shows where
    // the animal is, and the child says in, on or under
    const questions = mix([
      { animal: '🐱', thing: '📦', where: 'in', ask: ['Where is the kitten?', 'Mèo con ở đâu?'] },
      { animal: '🐦', thing: '🪑', where: 'on', ask: ['Where is the bird?', 'Chú chim ở đâu?'] },
      { animal: '⚽', thing: '🪑', where: 'under', ask: ['Where is the ball?', 'Quả bóng ở đâu?'] },
      { animal: '🐶', thing: '📦', where: 'on', ask: ['Where is the puppy?', 'Cún con ở đâu?'] },
      { animal: '🐭', thing: '📦', where: 'under', ask: ['Where is the mouse?', 'Chú chuột ở đâu?'] }
    ]).slice(0, rounds);
    const words = { in: ['In', 'Trong'], on: ['On', 'Trên'], under: ['Under', 'Dưới'] };

    let current = 0;
    while (current < rounds) {
      const q = questions[current];
      stage.innerHTML = '';
      controls.innerHTML = '';
      api.say(q.ask[0], q.ask[1]);
      const scene = el('div', 'w2-scene');
      scene.append(el('div', 'w2-thing', pic(q.thing)), el('div', 'w2-animal w2-' + q.where, pic(q.animal)));
      stage.appendChild(scene);

      const btns = (api.talent ? mix(['in', 'on', 'under'] as const) : (['in', 'on', 'under'] as const)).map(w => {
        const b = el('button', 'w2-btn', `<span>${T(words[w][0], words[w][1])}</span>`);
        b.dataset.where = w;
        controls.appendChild(b);
        return b;
      });

      const target = btns.find(b => b.dataset.where === q.where);
      api.plan(() => target, { maxActions: 4 });
      const clicked = await untilRight(api, btns, e => e === target);
      if (!clicked || api.closed) return;
      api.sfx.ding();
      current++;
      api.dots(rounds, current);
      await wait(300);
    }
    api.say('You understand positions so well! In, on, under are crystal clear!', 'Bé hiểu rõ các vị trí rồi! Trong, trên, dưới đều rất chuẩn!');
    await wait(1200);
    return api.win({ title: T('Position Explorer!', 'Bé Biết Vị Trí!') });
  }
});