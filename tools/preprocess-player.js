// Run with Node, passing the patched solver bundle and the public ES6 player script.
// Send stdout to a versioned player asset in the innertube-music solver directory.
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');

const [bundlePath, playerPath] = process.argv.slice(2);
if (!bundlePath || !playerPath) {
  throw new Error('Expected the EJS bundle and the ES6 player script paths');
}
const bundle = readFileSync(bundlePath, 'utf8');
const input = {
  type: 'player',
  player: readFileSync(playerPath, 'utf8'),
  requests: [],
  output_preprocessed: true,
};
const result = runInNewContext(bundle + '\n jsc(input)', { input, URL });
if (typeof result.preprocessed_player !== 'string') {
  throw new Error('EJS did not produce a preprocessed player');
}
process.stdout.write(result.preprocessed_player);
