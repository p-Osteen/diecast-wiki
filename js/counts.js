// Made by tools/build.mjs: the numbers in the menu of the release and model pages
for (const [k, n] of Object.entries({"all":4755,"minigt":2062,"tarmac":1609,"poprace":703,"almostreal":392})) { const el = document.querySelector('[data-n="' + k + '"]'); if (el) el.textContent = n.toLocaleString('en'); }
