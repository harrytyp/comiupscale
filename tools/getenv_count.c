/* LD_PRELOAD-Zeahler fuer getenv(): zaehlt jeden Aufruf und meldet am Ende
 * GETENV_CALLS=<n> auf stderr. Bau:
 *   gcc -shared -fPIC -o /tmp/getenv_count.so tools/getenv_count.c -ldl
 * Einsatz: LD_PRELOAD=/tmp/getenv_count.so <emulator> ...
 * Der Signalzweig ist noetig, weil der Aufnahmelauf (autopilot/sicht.sh) den
 * Emulator mit SIGTERM beendet; ein reiner Destructor laeuft dann nicht. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

typedef char *(*getenv_fn)(const char *);
static getenv_fn real_getenv;
static volatile long calls;
static volatile int printed;

static void print_calls(void) {
	if (printed) return;
	printed = 1;
	fprintf(stderr, "GETENV_CALLS=%ld\n", calls);
	fflush(stderr);
}
static void on_signal(int sig) {
	char buf[64];
	int n = snprintf(buf, sizeof buf, "GETENV_CALLS=%ld\n", calls);
	if (n > 0) { ssize_t r = write(2, buf, (size_t)n); (void)r; }
	_exit(128 + sig);
}
__attribute__((constructor)) static void init(void) {
	real_getenv = (getenv_fn)dlsym(RTLD_NEXT, "getenv");
	struct sigaction sa = {0};
	sa.sa_handler = on_signal; sigemptyset(&sa.sa_mask);
	sigaction(SIGTERM, &sa, NULL);
	sigaction(SIGINT, &sa, NULL);
}
__attribute__((destructor)) static void fini(void) { print_calls(); }

char *getenv(const char *name) {
	__sync_fetch_and_add(&calls, 1);
	return real_getenv(name);
}
