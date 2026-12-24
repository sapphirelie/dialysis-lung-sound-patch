const {chromium} = require('playwright'), path = require('path');
(async () => {
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  const p = await b.newPage({viewport: {width: 1100, height: 900}, deviceScaleFactor: 2});
  p.on('pageerror', e => console.log(e.message));
  await p.goto('file://' + path.join(__dirname, process.argv[2] || 'sheet.html'));
  await p.waitForFunction(() => document.title === 'ok');
  await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
  await p.locator('#w').screenshot({path: path.join(__dirname, '../../results', process.argv[3] || 'fig_cad.png')});
  await b.close();
})();
