"""Запуск пользовательского кода в одноразовом Docker-контейнере.

Контейнер получает только каталог с решением, не имеет сети, прав
root, записи в корневую ФС и лимитов на память/процессы. Это
единственный путь выполнения чужого кода, который включает судья.
"""

import logging
import os
import shutil
import subprocess
import time
import uuid

from .sandbox import SandboxResult, communicate_limited

logger = logging.getLogger(__name__)

DOCKER_BIN = shutil.which('docker') or 'docker'

_AVAILABILITY = {'checked_at': 0.0, 'ok': False}
_AVAILABILITY_TTL = 15.0


def docker_available(force=False):
    """Проверяет, отвечает ли демон Docker (результат кэшируется на 15 с)."""
    now = time.monotonic()
    if not force and now - _AVAILABILITY['checked_at'] < _AVAILABILITY_TTL:
        return _AVAILABILITY['ok']

    ok = False
    try:
        result = subprocess.run(
            [DOCKER_BIN, 'version', '--format', '{{.Server.Version}}'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        ok = result.returncode == 0
    except Exception:
        ok = False

    _AVAILABILITY['checked_at'] = now
    _AVAILABILITY['ok'] = ok
    return ok


def _bind(workdir, writable):
    """Спецификация тома; Docker Desktop понимает прямые слэши."""
    source = os.path.abspath(workdir).replace('\\', '/')
    mode = 'rw' if writable else 'ro'
    return f'{source}:/box:{mode}'


def run_in_container(cmd, input_data, timeout, workdir, *,
                     image, mem_mb=1024, fsize_mb=16, nproc=32,
                     writable=False, max_output=65536):
    """Выполняет cmd в контейнере image с каталогом workdir в /box."""
    if not image:
        return SandboxResult(error='судья: не настроен образ Docker')

    if not docker_available():
        return SandboxResult(
            error='судья недоступен: Docker не запущен. '
                  'Запустите Docker Desktop и повторите попытку.'
        )

    name = 'codesport-judge-' + uuid.uuid4().hex[:12]
    args = [
        DOCKER_BIN, 'run', '--rm', '-i', '--name', name,
        '--network', 'none',
        '--read-only',
        '--tmpfs', '/tmp:rw,nosuid,nodev,noexec,size=256m',
        '--memory', f'{int(mem_mb)}m',
        '--memory-swap', f'{int(mem_mb)}m',
        '--cpus', '4',
        '--pids-limit', '128',
        '--user', '65534:65534',
        '--cap-drop', 'ALL',
        '--security-opt', 'no-new-privileges',
        '--ulimit', 'nofile=1024:1024',
        '--stop-timeout', '1',
        '--init',
        '-e', 'HOME=/tmp',
        '-e', 'TMPDIR=/tmp',
        '-e', 'LANG=C.UTF-8',
        '-e', 'LC_ALL=C.UTF-8',
        '-e', 'PYTHONPYCACHEPREFIX=/tmp/pycache',
        '-e', 'PYTHONUNBUFFERED=1',
        '-v', _bind(workdir, writable),
        '-w', '/box',
        image,
        *cmd,
    ]

    try:
        proc = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
    except FileNotFoundError:
        return SandboxResult(error='судья недоступен: Docker не найден')
    except Exception as exc:
        return SandboxResult(error=f'судья недоступен: {exc}')

    def killer(p):
        for command in ([DOCKER_BIN, 'kill', name],
                        [DOCKER_BIN, 'rm', '-f', name]):
            try:
                subprocess.run(command, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5)
            except Exception:
                pass
        try:
            p.kill()
        except Exception:
            pass

    started = time.monotonic()
    # Небольшой запас на запуск контейнера: сам таймаут остаётся жёстким
    # на уровне решения (см. check ниже).
    out, err, timed_out, overflow = communicate_limited(
        proc, input_data, timeout + 1.0, max_output, kill=killer)
    elapsed = time.monotonic() - started

    if overflow:
        return SandboxResult(returncode=proc.returncode, stdout=out,
                             stderr=err, error='превышен лимит вывода',
                             overflow=True)

    if timed_out or elapsed > timeout + 1.0:
        return SandboxResult(timed_out=True)

    if proc.returncode == 125:
        return SandboxResult(
            returncode=125, stdout=out, stderr=err,
            error='судья: Docker не смог запустить контейнер: '
                  f'{(err or out).strip()[:500]}',
        )

    return SandboxResult(returncode=proc.returncode, stdout=out, stderr=err)
