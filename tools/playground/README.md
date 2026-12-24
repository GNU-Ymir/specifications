# The Run and Open buttons of the HTML book, and its playground

A Ymir listing of the HTML book gets a Run and an Open button, next to Copy, when `make html` is given a brokkr
able to target wasm32-wasip1:

```sh
WASI_SDK_PATH=/path/to/wasi-sdk make html PLAY_BROKKR=/path/to/brokkr
```

The exporter rebuilds the program of each listing as `tools/check_listings.py` does, compiles it to
WebAssembly, and writes it to `site/play/<key>.wasm` (the diagnostics of an error demo to
`site/play/<key>.txt`). A listing in the questions of an exercise only gets
the Open button, so that its answer is not one click away. A listing whose program does not compile as the book expects (several files, a
thread on wasm32) gets no button. Run executes the program in a worker of the page, under the listing
(`tools/html/play.js`, `play-core.js`, `play-worker.js`, `wasi.js`), with what its Input box holds as standard
input, and stops it after 10 seconds; for an error demo, it shows the diagnostics. The book never reaches a
server: the site serves the programs as static files.

Open is a link to the program in the playground, at `PLAYGROUND` (`https://play.ymir-lang.org/` by default):
the program, compressed, is in its fragment, `#code=`, as the Share button of the playground writes it. That is
where a program is edited, and its edits compiled by `server.py`, the compile service of the playground. It
only compiles: the program runs in the browser of the reader.

## Publishing

The service runs on the NUC, which the VPS reaches over WireGuard (10.8.0.2), as for GitLab and Plane: the VPS
serves `play.ymir-lang.org` and proxies it there.

`make deploy-html` downloads the latest brokkr release and the wasi-sdk into `.build-html/toolchain`
(`fetch-brokkr.sh`), and checks that the release compiles for wasm32-wasip1. If it does not, the site is
published without its Run and Open buttons, and a warning says so. If it does, the site is exported with them, then
the same release is deployed to the service (`make play-service`) before the site is updated:

1. `tools/playground/` is copied to `PLAY_DIR` (`~/ymir-play`) on `PLAY_HOST` (`nuc`);
2. `install-service.sh` builds there the image `ymir-play:<release>` of the same release (`Dockerfile`) and
   starts its containers (`compose.yml`);
3. the VPS checks that it reaches the service and that it compiles a program (`check-service.sh`);
4. the playground is published to `PLAY_SITE_DIR` (`/var/www/ymir-lang/play`) on the VPS.

If one of them fails, the site is not updated. The service and the listings are compiled by the same release
this way. The key of a program includes `brokkr --version`, so a new release never answers from the cache of
the old one.

The NUC needs Docker with Compose, and the deploying user in the `docker` group: nothing is installed on it
but the image, and nothing asks for sudo. Docker restarts the containers at boot and when they stop. The DNS
record of `play.ymir-lang.org`, its certificate and the Apache site below are set up once, by hand, on the VPS.

## The service

It runs in two containers of the image, which holds the release, the wasi-sdk, Python and socat, and nothing of
the NUC:

- `compile` runs `server.py --unix /run/ymir-play/compile.sock --cache /cache --uids 200000:65536`, with no
  network at all, and each compilation as a user id of its own;
- `front` runs socat on the network of the NUC: it takes `PLAY_BIND`:`PLAY_PORT` (10.8.0.2:8790) from
  `PLAY_PROXY` (10.8.0.1, the VPS) alone, and hands each connection to that socket, in a volume they share.

The compiler reads what anyone sends, so both are confined: a read-only system but the cache and the socket,
a private `/tmp`, no new privilege, Docker's filter of system calls. `front` runs as `nobody` with no
capability; `server.py` as root with none but `SETUID` and `SETGID`, so that it reads and writes nothing it does
not own, and gives each compilation a user id of the range: it compiles in a directory of its own, writes the
program or the diagnostics on a pipe, and every process of that id is killed when it ends, the processes it
left included. A flaw in brokkr, LLVM or the linker then reaches nothing of the NUC, neither its files, nor its
users, nor its network: the compiler has none. Nor does it reach the cache, `server.py` or the compilations of
others.

It needs nothing but Python 3 and the compiler, and bounds what a client can take (`--help` for the values).
The playground calls it from its own origin: the pages of another (`--origin`, none here) cannot read its
answers.



| bound | default | past it |
|---|---|---|
| a source | 64 KiB | 413 |
| the compilations of an address | 6 a minute, 3 at once | 429 and `Retry-After` |
| the compilations at once | 2, and 8 waiting | 503 and `Retry-After` |
| a compilation | 20 s, 40 s of CPU, 1.5 GiB of address space | 422, the compilation timed out or failed |
| its diagnostics | 256 KiB | cut |

A source already compiled is answered from the cache (512 MiB), whoever sends it, without counting. The
address of a client is the last of `X-Forwarded-For`, which only the VPS can send since `front` lets nothing
else in: another peer of the VPN cannot pose as several clients. `compile` has 2 processors and 3 GiB at most,
so GitLab and Plane keep the rest of the NUC.

## play.ymir-lang.org

The service has a domain of its own, so that its limits, its logs and its traffic stay apart from the book's,
and it can move to another machine, or behind a proxy, without the site changing. It serves the playground, a
page like play.rust-lang.org: an editor of a program, run with the service of the site, a menu of examples
taken from `examples/`, and Share, which puts the program, compressed, in the fragment of a link, so that no
server keeps it. A program opened from such a link is kept in the browser, and the fragment taken out of the
address, so that a reload keeps its edits. `make play-page` builds it from `page/` and the editor and runner
it shares with the Run buttons (`tools/html/play-core.js`); `make deploy-html` publishes it once the service is
installed.

Apache serves it on the VPS, and proxies `/compile` and `/version` to the NUC, the tunnel address of the NUC
(10.8.0.2) staying the same when its public address changes. Its site, `play.ymir-lang.org.conf`, drops the
forwarding headers the client sends, so that mod_proxy sets `X-Forwarded-For` to the client alone. It
redirects any other URL than a file of the page to `/`, and sends HSTS and a Content-Security-Policy letting the
page load nothing but its own files, run WebAssembly and call its own origin: the page has no inline script for
that reason (`theme.js`). It was set up with:

```sh
# the port 80 half of the site alone, for the challenge of the certificate
sed '/^<VirtualHost \*:443>/,$d' tools/playground/play.ymir-lang.org.conf | ssh vps 'cat > /tmp/play.conf &&
    sudo install -m 644 /tmp/play.conf /etc/apache2/sites-available/play.ymir-lang.org.conf &&
    sudo a2ensite play.ymir-lang.org && sudo apache2ctl configtest && sudo systemctl reload apache2'
ssh vps sudo certbot certonly --webroot -w /var/www/html -d play.ymir-lang.org
# then the whole site
ssh vps 'cat > /tmp/play.conf && sudo install -m 644 /tmp/play.conf /etc/apache2/sites-available/play.ymir-lang.org.conf &&
    sudo apache2ctl configtest && sudo systemctl reload apache2' < tools/playground/play.ymir-lang.org.conf
```

mod_reqtimeout, enabled by default on Ubuntu, drops a client sending its request too slowly. Apache has no
limit of the requests of an address without mod_qos or mod_evasive: the service counts them itself. Apache
serves the `.wasm` files of the book as `application/wasm` (`/etc/mime.types`); precompressing them
(`gzip -k site/play/*.wasm`, with mod_deflate or a `RewriteRule` to the `.gz`) divides what a click downloads
by about 3.

What none of this stops is a flood of the network itself: that is the job of the host of the VPS, or of a
proxy such as Cloudflare in front of `play.ymir-lang.org`.

## Trying it locally

```sh
make serve
```

It builds the site and the playground as `make deploy-html` does, with the same release in
`.build-html/toolchain` (`PLAY_TAG` for another), and serves them with `serve.py`: the book at
http://localhost:8000, whose Open buttons lead to the playground at http://localhost:8001. `serve.py` runs
`server.py` on port 8790 and forwards it the `/compile`, `/version` and `/health` of the playground, as Apache
does (`SERVE_PORT`, `SERVE_PLAY_PORT`, `SERVE_SERVICE_PORT` to change them). Ctrl+C stops them all. A page
edited afterwards only needs `make play-page` or `make html`, and a reload.
