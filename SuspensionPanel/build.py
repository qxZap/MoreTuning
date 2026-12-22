"""Our UI panel's widgets: panel_widgets.cpp -> D:/MT/UiCook (editor project) -> cooked into qxZap_SuspensionVisuals_P.
  python build.py            build, render previews (UiCook/Saved/panel_<axles>_<tab>_<view>_<asking>.png, ecu_<tab>.png, plate_<n>.png), cook, copy, check
  python build.py preview    stop after the previews
The game's font is only a stand-in in the project (same path): never copied."""
import re, shutil, subprocess, sys
from pathlib import Path
UE = Path('D:/Program Files/Epic Games/UE_5.5/Engine'); PROJ = Path('D:/MT/UiCook'); HERE = Path(__file__).parent
MOD = HERE.parent / 'qxZap_SuspensionVisuals_P/MotorTown/Content/QXPanel'
WANT = ['T_QX_WheelFront', 'T_QX_WheelTop', 'T_QX_WheelSide', 'T_QX_Coilover', 'W_QX_Row', 'W_QX_Axle', 'W_QX_Panel', 'W_QX_Card', 'W_QX_Choice', 'W_QX_Swatches', 'W_QX_Plate']
# axles, tab, view, asking; the first one twice: it renders before the textures are in
SHOTS = ['2 0 0 0', '2 0 0 0', '2 0 1 0', '2 0 2 0', '2 1 0 0', '2 2 0 0', '2 3 3 0', '2 4 3 0', '2 4 4 0', '2 5 3 0', '2 5 4 0', '2 0 0 1', '18 0 0 0']
ED = str(UE / 'Binaries/Win64/UnrealEditor-Cmd.exe')

def editor(log, *args, timeout):
    f = PROJ / 'Saved' / log; f.unlink(missing_ok=True)
    subprocess.run([ED, str(PROJ / 'UiCook.uproject'), *args, '-unattended', '-nosplash', '-nosound', f'-abslog={f}'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
    return f.read_text('utf-8', 'replace')

def main():
    shutil.copy(HERE / 'panel_widgets.cpp', PROJ / 'Source/UiCook/UiCook.cpp')
    out = subprocess.run([str(UE / 'Build/BatchFiles/Build.bat'), 'UiCookEditor', 'Win64', 'Development', f'-Project={PROJ / "UiCook.uproject"}',
                          '-NoHotReloadFromIDE'], capture_output=True, text=True, errors='replace')
    if out.returncode: sys.exit(out.stdout[-3000:])
    for f in (PROJ / 'Content/QXPanel').glob('*.uasset'): f.unlink()
    log = editor('build.log', '-ExecCmds=QX.Build,' + ','.join([f'QX.Shot {s}' for s in SHOTS] + [f'QX.ShotEcu {t}' for t in range(5)] + ['QX.ShotPlate 0', 'QX.ShotPlate 1']) + ',QX.Exit', '-RenderOffscreen', timeout=300)
    if 'QX RESULT OK' not in log: sys.exit('the widgets did not build: Saved/build.log')
    if 'preview' in sys.argv: return
    log = editor('cook.log', '-run=Cook', '-TargetPlatform=Windows', '-unversioned', f'-cookdir={PROJ / "Content/QXPanel"}', timeout=3600)
    copy()

def copy():
    src = PROJ / 'Saved/Cooked/Windows/UiCook/Content/QXPanel'
    MOD.mkdir(parents=True, exist_ok=True)
    for n in WANT:
        for e in ('.uasset', '.uexp'):
            assert (src / (n + e)).exists(), f'not cooked: {n}{e}'
            shutil.copy(src / (n + e), MOD / (n + e))
    extra = [f.name for f in src.iterdir() if f.stem not in WANT]
    assert not extra, f'cooked but not shipped: {extra}'
    # everything a widget points at must be ours, the engine's or in the game
    game = Path('D:/MT/Output/Exports/MotorTown/Content')
    for n in WANT:
        for ref in set(re.findall(rb'/(Game/[\w/]+)', (MOD / (n + '.uasset')).read_bytes())):
            p = ref.decode()[5:]
            assert p.startswith('QXPanel/') or (game / (p + '.uasset')).exists(), f'{n} needs /Game/{p}, which nothing ships'
    print('copied and checked:', ', '.join(WANT))

if __name__ == '__main__': copy() if 'copy' in sys.argv else main()
