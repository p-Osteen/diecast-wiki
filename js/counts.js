// Made by tools/build.mjs: the numbers in the menu of the release and model pages
for (const [k, n] of Object.entries({"all":4761,"minigt":2066,"tarmac":1610,"poprace":703,"almostreal":393})) { const el = document.querySelector('[data-n="' + k + '"]'); if (el) el.textContent = n.toLocaleString('en'); }
