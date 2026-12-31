// Made by tools/build.mjs: the numbers in the menu of the release and model pages
for (const [k, n] of Object.entries({"all":4770,"minigt":2063,"tarmac":1586,"poprace":739,"almostreal":393})) { const el = document.querySelector('[data-n="' + k + '"]'); if (el) el.textContent = n.toLocaleString('en'); }
