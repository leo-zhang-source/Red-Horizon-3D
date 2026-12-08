"""Deliberate finite lock fixture; root closes stdin after the actual CLI check."""
import fcntl,sys
with open(sys.argv[1],'a') as f:
    fcntl.flock(f.fileno(),fcntl.LOCK_EX)
    print('LOCKED',flush=True)
    sys.stdin.read()
    fcntl.flock(f.fileno(),fcntl.LOCK_UN)
