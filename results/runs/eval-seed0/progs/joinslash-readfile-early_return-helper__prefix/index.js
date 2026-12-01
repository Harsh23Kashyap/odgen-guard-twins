var http = require('http');
var fs = require('fs');
var path = require('path');
var root = path.join(__dirname, 'public');

function serve(req, res) {
  var file = path.normalize(path.join(root, '/', req.url));
  if (file.indexOf(root + path.sep) !== 0) { res.statusCode = 403; res.end(); return; }
  fs.readFile(file, function (err, data) { res.write(data); res.end(); });
}

http.createServer(function (req, res) {
  serve(req, res);
}).listen(8080, '127.0.0.1');
