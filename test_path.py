import sys
from pathlib import Path

print("Current directory:", Path.cwd())
print("\nContents of apps directory:")
apps_dir = Path.cwd() / 'apps'
if apps_dir.exists():
    for item in apps_dir.iterdir():
        if item.is_dir():
            print(f"  - {item.name}/")
            # Check for urls.py in each app
            urls_file = item / 'urls.py'
            if urls_file.exists():
                print(f"      has urls.py")
else:
    print("apps directory not found")

print("\nPython path:")
for path in sys.path:
    print(f"  {path}")

print("\nTrying to import accounts.urls...")
try:
    import apps.accounts.urls
    print("✓ apps.accounts.urls imported successfully")
except ImportError as e:
    print(f"✗ Failed: {e}")

try:
    import accounts.urls
    print("✓ accounts.urls imported successfully")
except ImportError as e:
    print(f"✗ Failed: {e}")