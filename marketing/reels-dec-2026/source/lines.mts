// The words of the two December 2026 Reels, from docs/launch-2027/channels/facebook-dec-2026.md ("The two videos").
// say: the voice line [en, vi]; speak: what the voice reads when it must differ from the caption (place names);
// word: the big word on screen [en, vi]; sec: how long the shot's footage is (each shot fades 0.5 s into the next).
export type Shot = { id: string, sec: number, say: [string, string], speak?: [string, string], word: [string, string], wordAt?: number, capAt?: number };
export const REELS: Record<string, { shots: Shot[], end: { id: string, say: [string, string], speak?: [string, string] } }> = {
  a: {
    shots: [
      { id: 'A1', sec: 3.8, say: ['Christmas has come to the valley!', 'Giáng sinh về thung lũng rồi!'], word: ['Giáng sinh / Christmas', 'Giáng sinh / Christmas'] },
      { id: 'A2', sec: 4.3, say: ['Lights in Sài Gòn...', 'Đèn lấp lánh ở Sài Gòn...'], speak: ['Lights in Saigon...', 'Đèn lấp lánh ở Sài Gòn...'], word: ['Sài Gòn', 'Sài Gòn'] },
      { id: 'A3', sec: 4.3, say: ['...and summer sun in Sydney.', '...và nắng hè ở Sydney.'], speak: ['and summer sun in Sydney.', 'và nắng hè ở Xít-ni.'], word: ['Sydney', 'Sydney'] },
      { id: 'A4', sec: 4.8, say: ['A Christmas cookie and Pass the Parcel, in two languages.', 'Bé nhận bánh quy, chơi Chuyền Quà bằng hai thứ tiếng.'], word: ['Merry Christmas · Giáng sinh an lành', 'Merry Christmas · Giáng sinh an lành'] },
      { id: 'A5', sec: 3.0, say: ['Two cultures, one home.', 'Hai nền văn hoá, một mái nhà.'], word: ['Two cultures, one home', 'Hai văn hoá, một mái nhà'] },
    ],
    end: { id: 'A6', say: ['Sparkle Valley.', 'Thung Lũng Lấp Lánh.'] },
  },
  b: {
    shots: [
      { id: 'B1', sec: 3.8, say: ['One tap changes the language.', 'Một chạm là đổi tiếng.'], word: ['English · Tiếng Việt', 'English · Tiếng Việt'] },
      { id: 'B2', sec: 4.5, say: ['Find the letter, hear it read aloud.', 'Bé tìm chữ cái, nghe đọc thành tiếng.'], word: ['Chữ cái / Letters', 'Chữ cái / Letters'] },
      { id: 'B3', sec: 3.6, say: ['Trace it with a finger.', 'Tập tô từng nét.'], word: ['Tập tô / Tracing', 'Tập tô / Tracing'] },
      { id: 'B4', sec: 3.6, say: ['Count...', 'Đếm số...'], speak: ['Count,', 'Đếm số,'], word: ['1 2 3', '1 2 3'] },
      { id: 'B5', sec: 4.5, say: ['...and listen to folk tales.', '...và nghe truyện cổ tích.'], speak: ['and listen to folk tales.', 'và nghe truyện cổ tích.'], word: ['Truyện cổ tích / Folk tales', 'Truyện cổ tích / Folk tales'] },
    ],
    end: { id: 'B6', say: ['Vietnamese and English, for your child.', 'Tiếng Việt và tiếng Anh, cho con.'] },
  },
};
export const PROMISE: [string, string] = ['Free · No ads · Plays offline', 'Miễn phí · Không quảng cáo · Chơi được khi không có mạng'];
export const FADE = 0.5, END = 3;
