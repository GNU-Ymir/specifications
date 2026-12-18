// The part of wasi_snapshot_preview1 a Ymir program needs to run in a browser: arguments, environment, clocks,
// stdin from a string, stdout and stderr handed to callbacks, sleeping and proc_exit. Any other call is ENOSYS.

const ESUCCESS = 0, EBADF = 8, EINVAL = 28, ENOSYS = 52, ESPIPE = 70;

export class WasiExit extends Error {
  constructor(code) { super(`exit ${code}`); this.code = code; }
}

export class Wasi {
  constructor({ args = [], env = {}, stdin = "", stdout = () => {}, stderr = () => {} } = {}) {
    const enc = new TextEncoder();
    this.args = args.map((a) => enc.encode(a + "\0"));
    this.env = Object.entries(env).map(([k, v]) => enc.encode(`${k}=${v}\0`));
    this.stdin = enc.encode(stdin);
    this.out = { 1: [stdout, new TextDecoder()], 2: [stderr, new TextDecoder()] };
    this.memory = null;
  }

  // Runs the _start of an instance, and returns its exit status
  start(instance) {
    this.memory = instance.exports.memory;
    try {
      instance.exports._start();
      return 0;
    } catch (e) {
      if (e instanceof WasiExit) return e.code;
      throw e;
    } finally {
      for (const [write, dec] of Object.values(this.out)) {
        const rest = dec.decode();
        if (rest) write(rest);
      }
    }
  }

  get imports() {
    const now = (id) => id === 0 ? BigInt(Date.now()) * 1000000n
      : BigInt(Math.round((performance.timeOrigin + performance.now()) * 1e6));
    const impl = {
      args_sizes_get: (argc, size) => this.sizes(this.args, argc, size),
      args_get: (argv, buf) => this.strings(this.args, argv, buf),
      environ_sizes_get: (count, size) => this.sizes(this.env, count, size),
      environ_get: (envp, buf) => this.strings(this.env, envp, buf),

      clock_time_get: (id, _precision, time) => {
        this.view().setBigUint64(time, now(id), true);
        return ESUCCESS;
      },
      clock_res_get: (_id, res) => { this.view().setBigUint64(res, 1000n, true); return ESUCCESS; },

      random_get: (buf, len) => {
        for (let at = 0; at < len; at += 65536)
          crypto.getRandomValues(new Uint8Array(this.memory.buffer, buf + at, Math.min(65536, len - at)));
        return ESUCCESS;
      },

      fd_write: (fd, iovs, count, written) => {
        const sink = this.out[fd];
        if (!sink) return EBADF;
        const view = this.view();
        let total = 0;
        for (let i = 0; i < count; i++) {
          const ptr = view.getUint32(iovs + i * 8, true), len = view.getUint32(iovs + i * 8 + 4, true);
          const text = sink[1].decode(new Uint8Array(this.memory.buffer, ptr, len), { stream: true });
          if (text) sink[0](text);
          total += len;
        }
        view.setUint32(written, total, true);
        return ESUCCESS;
      },

      fd_read: (fd, iovs, count, read) => {
        if (fd !== 0) return EBADF;
        const view = this.view(), mem = new Uint8Array(this.memory.buffer);
        let total = 0;
        for (let i = 0; i < count && this.stdin.length; i++) {
          const ptr = view.getUint32(iovs + i * 8, true), len = view.getUint32(iovs + i * 8 + 4, true);
          const n = Math.min(len, this.stdin.length);
          mem.set(this.stdin.subarray(0, n), ptr);
          this.stdin = this.stdin.subarray(n);
          total += n;
        }
        view.setUint32(read, total, true);
        return ESUCCESS;
      },

      fd_fdstat_get: (fd, stat) => {
        if (fd > 2) return EBADF;
        const view = this.view();
        view.setUint8(stat, 2);                // a character device
        view.setUint16(stat + 2, 0, true);
        view.setBigUint64(stat + 8, 0xffffffffn, true);
        view.setBigUint64(stat + 16, 0n, true);
        return ESUCCESS;
      },
      fd_close: (fd) => fd <= 2 ? ESUCCESS : EBADF,
      fd_seek: (fd) => fd <= 2 ? ESPIPE : EBADF,
      fd_prestat_get: () => EBADF,             // no directory is preopened
      fd_prestat_dir_name: () => EINVAL,

      // Waits for the clocks of the subscriptions, the only events there are; the program runs in a worker
      poll_oneoff: (subs, events, count, nevents) => {
        const view = this.view();
        let wait = null;
        for (let i = 0; i < count; i++) {
          const s = subs + i * 48;
          if (view.getUint8(s + 8) !== 0) continue;
          const id = view.getUint32(s + 16, true), timeout = view.getBigUint64(s + 24, true);
          const ns = view.getUint16(s + 40, true) & 1 ? timeout - now(id) : timeout;
          if (wait === null || ns < wait) wait = ns;
        }
        if (wait !== null && wait > 0n) {
          const end = performance.now() + Number(wait) / 1e6;
          while (performance.now() < end);
        }
        let n = 0;
        for (let i = 0; i < count; i++) {
          const s = subs + i * 48, e = events + n * 32;
          view.setBigUint64(e, view.getBigUint64(s, true), true);
          view.setUint16(e + 8, view.getUint8(s + 8) === 0 ? ESUCCESS : ENOSYS, true);
          view.setUint8(e + 10, view.getUint8(s + 8));
          n++;
        }
        view.setUint32(nevents, n, true);
        return ESUCCESS;
      },
      sched_yield: () => ESUCCESS,
      proc_exit: (code) => { throw new WasiExit(code); },
    };
    return { wasi_snapshot_preview1: new Proxy(impl, { get: (t, name) => t[name] ?? (() => ENOSYS) }) };
  }

  view() { return new DataView(this.memory.buffer); }

  sizes(list, count, size) {
    const view = this.view();
    view.setUint32(count, list.length, true);
    view.setUint32(size, list.reduce((n, s) => n + s.length, 0), true);
    return ESUCCESS;
  }

  strings(list, ptrs, buf) {
    const view = this.view(), mem = new Uint8Array(this.memory.buffer);
    list.forEach((s, i) => {
      view.setUint32(ptrs + i * 4, buf, true);
      mem.set(s, buf);
      buf += s.length;
    });
    return ESUCCESS;
  }
}
