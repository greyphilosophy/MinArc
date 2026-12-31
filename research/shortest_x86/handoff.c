// Linux x86-64 test fixture. Run only MinArc's freshly linked, checked loader
// in a private build directory. Never authorize its execveat request.
#define _GNU_SOURCE
#include <errno.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <fcntl.h>
#include <stddef.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

static int inspect(int listener, pid_t child) {
    struct pollfd event = {listener, POLLIN, 0};
    struct seccomp_notif req = {0};
    if (poll(&event, 1, 60000) <= 0) return 1;
    if (ioctl(listener, SECCOMP_IOCTL_NOTIF_RECV, &req)) return 2;
    if (req.pid != (unsigned)child || req.data.nr != SYS_execveat ||
        req.data.args[4] != AT_EMPTY_PATH) return 3;
    char path[96];
    snprintf(path, sizeof(path), "/proc/%d/fd/%llu", child,
             (unsigned long long)req.data.args[0]);
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) { perror("handoff"); return 4; }
    if (ioctl(listener, SECCOMP_IOCTL_NOTIF_ID_VALID, &req.id)) return 5;
    char buf[32768];
    for (;;) {
        ssize_t n = read(fd, buf, sizeof(buf));
        if (!n) break;
        if (n < 0 || fwrite(buf, 1, n, stdout) != (size_t)n) return 6;
    }
    return fclose(stdout) != 0;
}

int main(void) {
    struct sock_filter rules[] = {
        BPF_STMT(BPF_LD|BPF_W|BPF_ABS, offsetof(struct seccomp_data,nr)),
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K, SYS_execveat, 0, 1),
        BPF_STMT(BPF_RET|BPF_K, SECCOMP_RET_USER_NOTIF),
        BPF_STMT(BPF_RET|BPF_K, SECCOMP_RET_ALLOW)
    };
    struct sock_fprog prog = {sizeof(rules)/sizeof(*rules), rules};
    if (prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)) return 7;
    int listener = syscall(SYS_seccomp, SECCOMP_SET_MODE_FILTER,
                           SECCOMP_FILTER_FLAG_NEW_LISTENER, &prog);
    if (listener < 0) { perror("seccomp"); return 8; }
    pid_t child = fork();
    if (child < 0) return 9;
    if (!child) {
        close(listener);
        if (prctl(PR_SET_PDEATHSIG, SIGKILL) || getppid()==1) _exit(10);
        char *args[]={"./packed", NULL};
        execve(args[0], args, args+1);
        _exit(11);
    }
    int result=inspect(listener,child);
    kill(child, SIGKILL);
    int status;
    while(waitpid(child,&status,0)<0) if(errno!=EINTR) return 12;
    if (!WIFSIGNALED(status) || WTERMSIG(status)!=SIGKILL) return 13;
    return result;
}
