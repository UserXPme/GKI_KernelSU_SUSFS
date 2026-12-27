#!/usr/bin/env python3
"""Add epoll_pwait2 (syscall 441) to a 5.10 kernel. Usage: add_epoll_pwait2.py <kernel_dir>"""
import pathlib, sys

root = pathlib.Path(sys.argv[1])

def insert(path, before, text):
    p = root / path
    s = p.read_text()
    if "epoll_pwait2" in s:
        print("already present:", path)
        return
    if s.count(before) != 1:
        sys.exit(f"anchor not found exactly once in {path}: {before!r}")
    p.write_text(s.replace(before, text + before))
    print("patched:", path)

def body(kind, name, sigtype, sizetype, setmask):
    return f"""{kind}(epoll_pwait2, int, epfd, struct epoll_event __user *, events,
		int, maxevents, const struct __kernel_timespec __user *, timeout,
		const {sigtype} __user *, sigmask, {sizetype}, sigsetsize)
{{
	struct timespec64 ts;
	int ms = -1;
	int error;

	if (timeout) {{
		if (get_timespec64(&ts, timeout))
			return -EFAULT;
		if (!timespec64_valid(&ts))
			return -EINVAL;
		/* 5.10 waits in milliseconds: round up, never down */
		if (ts.tv_sec >= INT_MAX / MSEC_PER_SEC)
			ms = INT_MAX;
		else
			ms = ts.tv_sec * MSEC_PER_SEC +
			     DIV_ROUND_UP(ts.tv_nsec, NSEC_PER_MSEC);
	}}

	error = {setmask}(sigmask, sigsetsize);
	if (error)
		return error;

	error = do_epoll_wait(epfd, events, maxevents, ms);
	restore_saved_sigmask_unless(error == -EINTR);

	return error;
}}

"""

native = body("SYSCALL_DEFINE6", "", "sigset_t", "size_t", "set_user_sigmask")
compat = body("COMPAT_SYSCALL_DEFINE6", "", "compat_sigset_t", "compat_size_t",
              "set_compat_user_sigmask")

insert("fs/eventpoll.c", "static int __init eventpoll_init(void)",
       native + "#ifdef CONFIG_COMPAT\n" + compat + "#endif\n\n")
insert("include/uapi/asm-generic/unistd.h", "#define __NR_process_mrelease 448",
       "#define __NR_epoll_pwait2 441\n__SYSCALL(__NR_epoll_pwait2, sys_epoll_pwait2)\n")
insert("arch/arm64/include/asm/unistd32.h", "#define __NR_process_mrelease 448",
       "#define __NR_epoll_pwait2 441\n__SYSCALL(__NR_epoll_pwait2, compat_sys_epoll_pwait2)\n")
