var http = require('http');
var fs = require('fs');
var path = require('path');
var root = path.join(__dirname, 'public');

http.createServer(function (req, res) {
  var file = path.normalize(path.join(root, '/', path.basename(req.url)));
  fs.createReadStream(file).pipe(res);
}).listen(8080, '127.0.0.1');
