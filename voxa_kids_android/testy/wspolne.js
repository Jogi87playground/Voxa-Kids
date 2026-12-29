/* Wspólne kroki testów: przejście od logo do menu, tak jak zrobi to rodzic. */
exports.JEZYKI = ["de", "en", "es", "pl", "pt", "ru", "zh"];
exports.jezyk = async (p, lang) => {                     // logo, wybór języka i licencja
  await p.click(".splash"); await p.locator(".jezyki button").nth(exports.JEZYKI.indexOf(lang || "pl")).click(); await p.click(".foot .prim");
  await p.waitForSelector(".sec h1"); await p.click(".foot .prim");
};
exports.nowyProfil = async (p, imie, profil, lang) => {
  await exports.jezyk(p, lang);
  await p.click(".screen input[type=checkbox]"); await p.click(".foot .prim");
  await p.fill("#f-name", imie); await p.click(".foot .prim"); await p.locator(".foot button").nth(1).click();
  if (profil) await p.selectOption("#f-prof", profil);
  await p.click(".foot .prim"); 
};
exports.wybor = async p => { await p.click(".splash"); await p.click(".wybor .last"); };
