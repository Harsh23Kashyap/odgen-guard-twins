"""Authored Node.js file servers that differ only in how the request path is guarded."""
import itertools
import json
import os

PATHS = {
    "join": "path.join(root, req.url)",
    "concat": "root + req.url",
    "joinslash": "path.join(root, '/', req.url)",
}
DEV_PATHS = {"dotprefix": "'./public' + req.url"}
READS = {
    "readfile": "fs.readFile(file, function (err, data) { res.write(data); res.end(); });",
    "stream": "fs.createReadStream(file).pipe(res);",
}
STYLES = ("early_return", "else_block")
LOCATIONS = ("inline", "helper")
GUARDS = {
    "none": None,
    "prefix": "file.indexOf(root + path.sep) !== 0",
    "dotdot": "req.url.indexOf('..') !== -1",
    "basename": None,
    "constant": "true",
}
PRIMARY_GUARD = "prefix"


def _body(path_expr, read, style, guard_name):
    if guard_name == "basename":
        path_expr = path_expr.replace("req.url", "path.basename(req.url)")
    lines = [f"var file = path.normalize({path_expr});"]
    cond = GUARDS[guard_name]
    block = "res.statusCode = 403; res.end();"
    if cond is None:
        lines.append(read)
    elif style == "early_return":
        lines += [f"if ({cond}) {{ {block} return; }}", read]
    else:
        lines += [f"if ({cond}) {{ {block} }} else {{ {read} }}"]
    return lines


def program(path_expr, read, style, location, guard_name):
    body = _body(path_expr, read, style, guard_name)
    out = ["var http = require('http');", "var fs = require('fs');", "var path = require('path');",
           "var root = path.join(__dirname, 'public');", ""]
    if location == "helper":
        out += ["function serve(req, res) {"] + ["  " + b for b in body] + ["}", "",
                "http.createServer(function (req, res) {", "  serve(req, res);", "}).listen(8080, '127.0.0.1');"]
    else:
        out += ["http.createServer(function (req, res) {"] + ["  " + b for b in body] + ["}).listen(8080, '127.0.0.1');"]
    return "\n".join(out) + "\n"


def templates(dev=False):
    paths = DEV_PATHS if dev else PATHS
    for p, r, s, loc in itertools.product(sorted(paths), sorted(READS), STYLES, LOCATIONS):
        yield {"template": f"{p}-{r}-{s}-{loc}", "path": p, "read": r, "style": s, "location": loc}


def write_package(dest, path_key, read_key, style, location, guard_name, dev=False):
    """One npm-style package per program, so ODGen runs it through the same package entry as the artifact."""
    paths = DEV_PATHS if dev else PATHS
    os.makedirs(dest, exist_ok=False)
    with open(os.path.join(dest, "index.js"), "x") as f:
        f.write(program(paths[path_key], READS[read_key], style, location, guard_name))
    with open(os.path.join(dest, "package.json"), "x") as f:
        json.dump({"name": os.path.basename(dest).lower(), "version": "1.0.0", "main": "index.js"}, f)
    return dest
