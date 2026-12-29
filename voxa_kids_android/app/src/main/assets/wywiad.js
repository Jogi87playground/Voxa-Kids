/* Wywiad „Poznajmy dziecko”: te same pytania i te same zasady co w voxa/intake.py (sprawdza to testy/zgodnosc.py). */
var Intake = (function () {
  function many(a, k) { var v = a[k] || []; return Array.isArray(v) ? v : [v]; }
  function has(l, x) { return l.indexOf(x) >= 0; }
  function recommend(a) {
    a = a || {};
    var dx = many(a, "diagnoses"), why = [], seiz = has(["past", "controlled", "active"], a.seizures), prof;
    if (seiz || a.light === "yes" || a.overstim === "often") {
      prof = "spokojny"; var w = [];
      if (seiz) w.push(tl("padaczka lub napady"));
      if (a.light === "yes") w.push(tl("wrażliwość na światło"));
      if (a.overstim === "often") w.push(tl("częste przebodźcowanie"));
      why.push(tl("Profil „Spokojny”: {0}.", w.join(", ")));
    } else if (has(dx, "autism")) { prof = "asd"; why.push(tl("Profil „Spektrum autyzmu”: przewidywalny, spokojny układ.")); }
    else if (has(dx, "speech") || a.understand === "weak") { prof = "afazja"; why.push(tl("Profil „Afazja”: wolniejszy, wyraźny lektor.")); }
    else if (has(dx, "environment")) { prof = "deprywacja"; why.push(tl("Profil „Opóźnienie środowiskowe”: ciepłe kolory i pochwały.")); }
    else if (dx.length && dx.every(function (d) { return d === "none"; }) && (!a.speech_now || has(["phrases", "sentences"], a.speech_now)) && (!a.understand || a.understand === "good")) {
      prof = "wspomagajacy"; why.push(tl("Profil „Bez trudności – ćwiczenia wspomagające”: wywiad nie wskazuje trudności, pełny zestaw ćwiczeń w zwykłym tempie."));
    } else { prof = "asd"; why.push(tl("Profil startowy „Spektrum autyzmu”: spokojny i przewidywalny; można go zmienić.")); }
    var p = C.profiles[prof], s = { profile: prof, tiles: p.tiles, speech_rate: p.speech_rate, low_stim: +p.low_stim, high_contrast: +p.high_contrast, animations: +p.animations,
      praise: +p.praise, grey: +!!p.grey, voice_games: +(p.voice_games !== false), ritual: +!!p.ritual, dim: 100, breath_game: 0, pace: "auto" };
    function tiles(n, t) { if (s.tiles > n) { s.tiles = n; why.push(tl("Kart na ekranie najwyżej: {0} ({1}).", n, t)); } }
    if (seiz) { s.voice_games = 0; s.breath_game = 0; why.push(tl("Gry głosowe i oddechowe wyłączone, dopóki neurolog nie zdecyduje inaczej (szybkie, głębokie oddychanie może u niektórych dzieci wywołać napad).")); }
    if (a.light === "yes") { s.grey = 1; s.animations = 0; s.low_stim = 1; s.dim = 70; why.push(tl("Szare barwy, przyciemniony ekran (70%) i brak animacji: dziecko źle znosi światło.")); }
    else if (a.light === "unknown" && seiz) { s.animations = 0; why.push(tl("Bez animacji: przy padaczce lepiej ostrożnie, dopóki nie wiadomo, jak dziecko znosi obraz.")); }
    var media = has(["1_2h", "gt2h"], a.tv) || a.cartoons === "fast", over = has(["sometimes", "often"], a.overstim);
    if (media || over) { s.low_stim = 1; s.animations = 0; s.ritual = 1; why.push((media ? tl("Tryb spokojny (stonowane barwy, bez animacji, stały rytuał): dużo szybkich bajek i ekranów.") : tl("Tryb spokojny (stonowane barwy, bez animacji, stały rytuał): dziecko bywa przebodźcowane."))); }
    if (media) why.push(tl("Zalecenie (nie warunek): najwyżej ok. 30 minut spokojnej bajki dziennie."));
    if (has(dx, "adhd") || a.attention === "lt2") { s.low_stim = 1; s.animations = 0; s.ritual = 1; tiles(4, tl("krótkie skupienie uwagi")); }
    if (has(dx, "autism")) { s.ritual = 1; if (s.praise) { s.praise = 0; why.push(tl("Bez głośnych pochwał: przewidywalność jest ważniejsza.")); } }
    if (a.temper === "excited" || has(dx, "adhd") || over) { s.pace = "slow"; why.push(tl("Wolniejsze tempo ćwiczeń: dłuższa pauza przed poleceniem i po dobrej odpowiedzi, żeby dziecko się wsłuchało i nie nakręcało.")); }
    else if (a.temper === "calm" && prof !== "spokojny") { s.pace = "fast"; why.push(tl("Szybsze tempo ćwiczeń: krótsze pauzy, żeby ożywić bardzo spokojne dziecko.")); }
    if (has(["some", "strong"], a.sound) && s.praise) { s.praise = 0; why.push(tl("Bez dźwiękowych pochwał: głośne dźwięki drażnią dziecko.")); }
    if (a.sound === "strong") s.speech_rate = Math.min(s.speech_rate, .85);
    if (has(["glasses", "weak"], a.sight) || has(dx, "vision")) { s.high_contrast = 1; why.push(tl("Wysoki kontrast: łatwiej zobaczyć obrazki.")); if (a.sight === "weak") tiles(2, tl("duże obrazki przy słabym wzroku")); }
    if (has(dx, "hearing")) { s.prefer_caregiver_voice = 1; why.push(tl("Głos mamy lub taty zamiast lektora, gdy jest nagrany: znany głos łatwiej usłyszeć.")); }
    if (a.age === "lt3") tiles(2, tl("małe dziecko")); else if (a.age === "3_4") tiles(4, tl("wiek 3–4 lata"));
    if (a.understand === "weak") { s.speech_rate = Math.min(s.speech_rate, .75); why.push(tl("Wolniejszy lektor (75%): dziecko słabo rozumie mowę.")); }
    else if (a.understand === "partial") s.speech_rate = Math.min(s.speech_rate, .85);
    if (a.speech_now === "none") tiles(4, tl("dziecko jeszcze nie mówi, zaczynamy od kilku obrazków"));
    if (has(many(a, "goals"), "breathing")) why.push(s.voice_games ? tl("Gra „Usypianie zwierzaka” (oddech) jest dostępna w Biofeedbacku.") : tl("Cel „oddech”: grę oddechową opiekun może włączyć po zgodzie neurologa (Profil → gra oddechowa mimo blokady)."));
    s.session_minutes = parseInt(a.session, 10) || 0;
    why.push(s.session_minutes ? tl("Sesja {0} min, tak jak ustaliliście z terapeutą.", s.session_minutes) : tl("Długość sesji: bez limitu, dopóki nie ustalicie jej z terapeutą."));
    return [prof, s, why];
  }
  // różnice tej wersji: nie ma nagrań opiekuna, a „Usypianie misia” jest w Wyciszeniu
  function reasons(why) {
    return why.filter(function (w) { return w !== tl("Głos mamy lub taty zamiast lektora, gdy jest nagrany: znany głos łatwiej usłyszeć."); }).map(function (w) {
      return w === tl("Gra „Usypianie zwierzaka” (oddech) jest dostępna w Biofeedbacku.") ? tl("Ćwiczenie „Usypianie misia” (oddech) jest w module Wyciszenie.") : w === tl("Cel „oddech”: grę oddechową opiekun może włączyć po zgodzie neurologa (Profil → gra oddechowa mimo blokady).") ? tl("Cel „oddech”: „Usypianie misia” działa bez mikrofonu, z kołem. Mikrofon opiekun może włączyć po zgodzie neurologa.") : w;
    });
  }
  function apply(c, a) {                               // powtórzony wywiad nie włącza gier, które ktoś wyłączył
    var r = recommend(a), s = r[1], voice = c.voice_games, breath = c.breath_game;
    Object.keys(s).forEach(function (k) { if (k !== "session_minutes" && k !== "prefer_caregiver_voice") c[k] = typeof s[k] === "number" && has(["low_stim", "high_contrast", "animations", "praise", "grey", "voice_games", "ritual", "breath_game"], k) ? !!s[k] : s[k]; });
    c.session = s.session_minutes;
    if (c.intake !== undefined) { if (voice === false) c.voice_games = false; if (!breath) c.breath_game = false; }
    c.intake = a;
  }
  return { recommend: recommend, reasons: reasons, apply: apply };
})();
if (typeof module !== "undefined") module.exports = Intake;
