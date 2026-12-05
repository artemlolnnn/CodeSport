"""Единая точка запуска пользовательского кода.

По умолчанию — Docker-контейнер. Если Docker недоступен, запуск
отклоняется: выполнять чужой код на хосте без изоляции нельзя.
"""

import logging

from django.conf import settings

from .sandbox import SandboxResult, run_sandboxed

logger = logging.getLogger(__name__)


def judge_ready():
    """True, если судья может безопасно выполнить код."""
    if getattr(settings, 'JUDGE_USE_DOCKER', True):
        from .docker import docker_available
        return docker_available()

    if not getattr(settings, 'JUDGE_ALLOW_UNSANDBOXED', False):
        return False

    return True


def unavailable_reason():
    if getattr(settings, 'JUDGE_USE_DOCKER', True):
        return ('Судья недоступен: Docker не запущен. '
                'Запустите Docker Desktop и повторите попытку.')
    return ('Судья недоступен: изолированный запуск не настроен, '
            'а запуск без изоляции выключен.')


def execute(cmd, input_data, timeout, workdir, *, image,
            mem_mb=256, fsize_mb=16, nproc=32, writable=False,
            max_output=None):
    limit = max_output or getattr(settings, 'JUDGE_MAX_OUTPUT_BYTES', 65536)

    if getattr(settings, 'JUDGE_USE_DOCKER', True):
        from .docker import run_in_container
        return run_in_container(
            cmd, input_data, timeout, workdir,
            image=image, mem_mb=mem_mb, fsize_mb=fsize_mb, nproc=nproc,
            writable=writable, max_output=limit,
        )

    if not getattr(settings, 'JUDGE_ALLOW_UNSANDBOXED', False):
        logger.error('Judge: изоляция недоступна, запуск кода отклонён.')
        return SandboxResult(error=unavailable_reason())

    logger.warning('Judge: выполнение без изоляции (JUDGE_ALLOW_UNSANDBOXED).')
    return run_sandboxed(
        cmd, input_data, timeout, workdir,
        mem_mb=mem_mb, fsize_mb=fsize_mb, nproc=nproc,
        max_output=limit,
    )
