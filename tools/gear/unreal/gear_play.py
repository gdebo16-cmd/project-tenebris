"""Plays L_GearCheck by itself and runs a list of steps (a generator that yields seconds of game time to wait).
The tick hook is always removed at the end, also after an error, and Play is stopped."""
import os
import unreal

S = {}
OUT = os.path.abspath(unreal.Paths.project_saved_dir()).replace(os.sep, "/") + "/GearCheck"


def start(steps, limit=90.0):
    stop()
    os.makedirs(OUT, exist_ok=True)
    S.clear(); S.update(steps=steps, wait=0.0, clock=None, real=0.0, limit=limit, gen=None, lines=[])
    if os.path.exists(OUT + "/done.txt"):
        os.remove(OUT + "/done.txt")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
    S["h"] = unreal.register_slate_post_tick_callback(_tick)


def stop():
    if S.get("h"):
        unreal.unregister_slate_post_tick_callback(S["h"]); S["h"] = None
        lv = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if lv.is_in_play_in_editor():
            lv.editor_request_end_play()
        with open(OUT + "/done.txt", "w") as f:
            f.write("\n".join(S["lines"]) + "\nEND\n")


def note(*a):
    S["lines"].append(" ".join(str(x) for x in a))


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def cmd(text):
    unreal.SystemLibrary.execute_console_command(world(), text)


def shot(name, w=1280, h=720):
    cmd('HighResShot %dx%d filename="%s/%s.png"' % (w, h, OUT, name))


def _tick(dt):
    try:
        S["real"] += dt
        w = world()
        pawn = unreal.GameplayStatics.get_player_pawn(w, 0) if w else None
        if S["real"] > S["limit"]:
            note("TIME LIMIT"); return stop()
        if not pawn:
            return
        now = unreal.GameplayStatics.get_time_seconds(w)
        if S["gen"] is None:
            S["gen"] = S["steps"](w, pawn); S["wait"] = now + 1.0
        if now >= S["wait"]:
            S["wait"] = now + next(S["gen"])
    except StopIteration:
        stop()
    except Exception as e:
        import traceback
        note("SCRIPT ERROR", traceback.format_exc()); stop()
