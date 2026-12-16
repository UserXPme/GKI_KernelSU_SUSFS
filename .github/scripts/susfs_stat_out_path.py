import re, sys
root, patch = sys.argv[1], sys.argv[2]
src = open(f"{root}/fs/stat.c").read()
if "goto out_path;" not in src:
    print("fs/stat.c has no out_path - nothing to do"); sys.exit(0)
p = open(f"{root}/{patch}").read()
old = " \terror = vfs_getattr(&path, stat, request_mask, flags);\n+#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n"
new = " \terror = vfs_getattr(&path, stat, request_mask, flags);\n \tif (error)\n \t\tgoto out_path;\n+#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n"
if old not in p:
    print("hunk shape not found - nothing to do"); sys.exit(0)
p = p.replace(old, new, 1)
p, n = re.subn(r"(@@ -254,)12( \+\d+,)37( @@ static int vfs_statx)", r"\g<1>14\g<2>39\g<3>", p, count=1)
open(f"{root}/{patch}", "w").write(p)
print(f"adapted stat.c hunk (header fixed: {n})")
