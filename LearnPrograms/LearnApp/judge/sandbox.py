import os
import signal
import subprocess
import threading

try:
    import resource
    import pwd
    HAS_RLIMIT = os.name == 'posix'
except ImportError:
    resource = None
    pwd = None
    HAS_RLIMIT = False


class SandboxResult:
    __slots__ = ('returncode', 'stdout', 'stderr', 'timed_out', 'error',
                 'overflow')

    def __init__(self, returncode=None, stdout='', stderr='',
                 timed_out=False, error=None, overflow=False):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out
        self.error = error
        self.overflow = overflow


IS_WINDOWS = os.name == 'nt'


def _make_env(workdir, extra=None):
    if IS_WINDOWS:
        # Windows: наследуем родительское окружение — SYSTEMROOT,
        # USERPROFILE, TEMP и прочее нужны для запуска python.exe и CRT.
        env = dict(os.environ)
        env.update({
            'PYTHONDONTWRITEBYTECODE': '1',
            'PYTHONUNBUFFERED': '1',
            'TMP': workdir,
            'TEMP': workdir,
            'TMPDIR': workdir,
            'HOME': workdir,
            'USERPROFILE': workdir,
        })
    else:
        # Unix: минимальное окружение, изоляция от секретов проекта.
        env = {
            'PATH': '/usr/local/bin:/usr/bin:/bin',
            'LANG': 'C.UTF-8',
            'LC_ALL': 'C.UTF-8',
            'HOME': workdir,
            'TMPDIR': workdir,
            'PYTHONDONTWRITEBYTECODE': '1',
            'PYTHONUNBUFFERED': '1',
        }
    if extra:
        env.update(extra)
    return env

def _popen_kwargs():
    if IS_WINDOWS:
        return {
            'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP
                             | subprocess.CREATE_NO_WINDOW,
        }
    return {'start_new_session': True}


def _nobody_ids():
    """(uid, gid) непривилегированного пользователя, если мы root."""
    if not HAS_RLIMIT or os.getuid() != 0:
        return None, None
    for name in ('nobody', 'daemon', 'www-data'):
        try:
            e = pwd.getpwnam(name)
            return e.pw_uid, e.pw_gid
        except KeyError:
            continue
    return None, None


def _make_preexec(mem_mb, cpu_sec, fsize_mb, nproc, uid, gid):
    def preexec():
        # Своя process group — можно убить всё дерево процессов на таймауте
        os.setsid()

        if resource is not None:
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_sec, cpu_sec + 1))

            # Адресное пространство = защита от fork-bomb по памяти
            mem = mem_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (mem, mem))

            # Максимальный размер файла — защита от забивания диска
            fsize = fsize_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_FSIZE, (fsize, fsize))

            # Максимум процессов/потоков — защита от fork-bomb
            resource.setrlimit(resource.RLIMIT_NPROC, (nproc, nproc))

            # Никаких core-дампов (иначе сольёт память на диск)
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

            # Максимум открытых файлов
            try:
                resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
            except (ValueError, OSError):
                pass

        # Drop privileges — ПОСЛЕ всех setrlimit
        if uid is not None:
            try:
                os.setgroups([])
                os.setgid(gid)
                os.setuid(uid)
            except OSError:
                pass

    return preexec


def _kill_group(proc):
    """Убить процесс и всех его потомков, кроссплатформенно."""
    if IS_WINDOWS:
        try:
            subprocess.run(
                ['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=3,
            )
        except Exception:
            pass
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.wait(timeout=3)
        except Exception:
            pass
        # Принудительно закрываем пайпы — иначе reader-потоки
        # в Popen.communicate() будут висеть до конца жизни процесса Django
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe:
                try:
                    pipe.close()
                except Exception:
                    pass
        return

    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass
    try:
        proc.wait(timeout=3)
    except Exception:
        pass


def communicate_limited(proc, input_data, timeout, max_bytes, kill=None):
    """Обмен с процессом с жёстким лимитом на размер вывода.

    Возвращает (stdout, stderr, timed_out, overflow). Как только вывод
    превышает max_bytes, процесс убивается: иначе гигабайты stdout
    съедят память процесса Django.
    """
    kill = kill or _kill_group
    out_chunks, err_chunks = [], []
    overflow = []

    def reader(stream, sink):
        total = 0
        try:
            while True:
                chunk = stream.read(8192)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    overflow.append(True)
                    kill(proc)
                    break
                sink.append(chunk)
        except (ValueError, OSError):
            pass

    def writer():
        try:
            if input_data:
                proc.stdin.write(input_data)
            proc.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            pass

    threads = [
        threading.Thread(target=reader, args=(proc.stdout, out_chunks), daemon=True),
        threading.Thread(target=reader, args=(proc.stderr, err_chunks), daemon=True),
        threading.Thread(target=writer, daemon=True),
    ]
    for thread in threads:
        thread.start()

    timed_out = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        kill(proc)
        try:
            proc.wait(timeout=5)
        except Exception:
            pass

    for thread in threads:
        thread.join(timeout=3)

    return (''.join(out_chunks).strip(),
            ''.join(err_chunks).strip(),
            timed_out,
            bool(overflow))


def run_sandboxed(cmd, input_data, timeout, workdir,
                  mem_mb=256, cpu_sec=None, fsize_mb=16, nproc=32,
                  env=None, max_output=65536):
    """
    Запускает cmd с:
      - собственной process group (таймаут убивает всё дерево)
      - rlimits на CPU / память / размер файла / число процессов
      - сбросом привилегий до nobody, если мы root
      - cwd = workdir (изолированная временная папка)
      - чистым env без секретов проекта

    ВАЖНО: на Windows rlimits и сброс привилегий недоступны, изоляции
    фактически нет. Используйте judge.runner (Docker), а не этот путь.
    """
    if cpu_sec is None:
        cpu_sec = max(1, int(timeout) + 1)

    uid, gid = _nobody_ids()

    # workdir должен принадлежать nobody и быть приватным
    if uid is not None:
        try:
            os.chown(workdir, uid, gid)
            os.chmod(workdir, 0o700)
        except OSError:
            pass

    base_env = _make_env(workdir, env)
    if env:
        base_env.update(env)

    preexec = _make_preexec(mem_mb, cpu_sec, fsize_mb, nproc, uid, gid) \
        if os.name == 'posix' else None

    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=workdir,
            env=base_env,
            preexec_fn=preexec,
            **_popen_kwargs(),
        )
    except FileNotFoundError as e:
        return SandboxResult(error=f'executable not found: {e}')
    except Exception as e:
        return SandboxResult(error=f'failed to start: {e}')

    out, err, timed_out, overflow = communicate_limited(
        proc, input_data, timeout, max_output)

    if overflow:
        return SandboxResult(returncode=proc.returncode, stdout=out, stderr=err,
                             error='превышен лимит вывода', overflow=True)

    if timed_out:
        return SandboxResult(timed_out=True)

    return SandboxResult(
        returncode=proc.returncode,
        stdout=out,
        stderr=err,
    )
