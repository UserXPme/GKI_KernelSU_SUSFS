#!/usr/bin/env python3
"""Turn off drm 'valid clones' check (HyperOS flicker). Usage: fix_hyperos_flicker.py <kernel_dir>"""
import pathlib, sys

p = pathlib.Path(sys.argv[1]) / "drivers/gpu/drm/drm_atomic_helper.c"
s = p.read_text()

call = """		ret = drm_atomic_check_valid_clones(state, crtc);
		if (ret != 0)
			return ret;
"""
decl = "static int drm_atomic_check_valid_clones("

if "drm_atomic_check_valid_clones" not in s:
    print("check not present (older kernel), nothing to do")
    sys.exit(0)
if s.count(call) != 1 or s.count(decl) != 1:
    sys.exit("code differs from expected, not patched")

s = s.replace(call, "")
s = s.replace(decl, "static int __maybe_unused drm_atomic_check_valid_clones(")
p.write_text(s)
print("patched: drm_atomic_helper.c")
