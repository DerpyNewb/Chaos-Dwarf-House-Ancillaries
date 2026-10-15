"""Run the shipped commission Lua under Lua 5.1 against a stubbed campaign and check the dilemma queue.

    py tools/check_commission_queue.py              check the staged zzz_derpy_chd_commission.lua
    py tools/check_commission_queue.py <file.lua>   check another copy (a carve out of a pack)
    py tools/check_commission_queue.py --selftest   prove the check fails when the recovery is cut out

The queue is saved with the game, and push() only puts a dilemma up when its rite lands at the
head, so ONE dilemma that never drew used to shut every later commission out for the rest of the
campaign with nothing in the log. This drives the real file through: a normal commission, a lost
dilemma (recovered once at the next turn start, dropped at the one after, queue usable again), a
save from before the recovery existed, a gamble with nothing pending, and a completion on the
same turn the head went up (must not double up). Needs C:\\Program Files (x86)\\Lua\\5.1\\lua.exe.
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_EXE = r"C:\Program Files (x86)\Lua\5.1\lua.exe"
SHIPPED = os.path.join(ROOT, "Modding Files", "pack", "script", "campaign", "mod",
                       "zzz_derpy_chd_commission.lua")

HARNESS = r'''
local path = arg[1]
local F = "wh3_dlc23_chd_conclave"
local LESSER = "derpy_chd_commission_lesser"
local listeners, tick_cbs, saved, launches, logs, locks = {}, {}, {}, {}, {}, {}
local TURN, ACTIVE = 1, nil

local function noop() end
local sink = setmetatable({}, { __index = function() return noop end })
setmetatable(_G, { __index = function(_, k) return noop end })

function out(msg) logs[#logs + 1] = tostring(msg) end

local faction = {
	name = function() return F end,
	is_null_interface = function() return false end,
	culture = function() return "wh3_dlc23_chd_chaos_dwarfs" end,
	is_human = function() return true end,
	ancillary_exists = function() return false end,
	rituals = function()
		return { active_rituals = function()
			return {
				num_items = function() return ACTIVE and 1 or 0 end,
				item_at = function() return { ritual_key = function() return ACTIVE end } end,
			}
		end }
	end,
}

core = setmetatable({ add_listener = function(_, name, event, cond, fn)
	listeners[#listeners + 1] = { name = name, event = event, cond = cond, fn = fn }
end }, { __index = function() return noop end })

cm = setmetatable({
	add_first_tick_callback = function(_, fn) tick_cbs[#tick_cbs + 1] = fn end,
	set_saved_value = function(_, k, v) saved[k] = v end,
	get_saved_value = function(_, k) return saved[k] end,
	model = function() return { turn_number = function() return TURN end } end,
	random_number = function() return 1 end,
	lock_ritual = function(_, _, k) locks[#locks + 1] = "lock " .. k end,
	unlock_ritual = function(_, _, k) locks[#locks + 1] = "unlock " .. k end,
	create_dilemma_builder = function(_, key)
		return setmetatable({ key = key }, { __index = function() return noop end })
	end,
	create_payload = function() return sink end,
	launch_custom_dilemma_from_builder = function(_, b)
		launches[#launches + 1] = { key = b.key, turn = TURN }
	end,
	get_local_faction_name = function() return F end,
	get_local_faction = function() return faction end,
}, { __index = function() return noop end })

local function fire(event, ctx)
	for _, l in ipairs(listeners) do
		if l.event == event and (l.cond == true or l.cond(ctx)) then l.fn(ctx) end
	end
end
local function completed(rk)
	fire("RitualCompletedEvent", {
		ritual = function() return { ritual_key = function() return rk end,
			is_null_interface = function() return false end } end,
		performing_faction = function() return faction end,
		succeeded = function() return true end,
	})
end
local function turn_start(n) TURN = n; fire("FactionTurnStart", { faction = function() return faction end }) end
local function answer(dk)
	fire("DilemmaChoiceMadeEvent", { dilemma = function() return dk end,
		faction = function() return faction end, choice_key = function() return "FIRST" end })
end
local function reload()
	-- a save/load round trip: the saved values survive, the Lua state does not
	local copy = {}
	local function deep(v) if type(v) ~= "table" then return v end
		local t = {}; for k, x in pairs(v) do t[k] = deep(x) end; return t end
	for k, v in pairs(saved) do copy[k] = deep(v) end
	saved = copy
	for _, fn in ipairs(tick_cbs) do fn() end
end
local function count(key) local n = 0
	for _, l in ipairs(launches) do if l.key == key then n = n + 1 end end; return n end

local fails = 0
local function check(cond, what)
	if not cond then fails = fails + 1; print("FAIL  " .. what) else print("ok    " .. what) end
end

dofile(path)
for _, fn in ipairs(tick_cbs) do fn() end

-- 1. a commission that behaves: one dilemma, answered, nothing after
turn_start(5); completed(LESSER)
check(#launches == 1, "completion puts one dilemma up")
answer(LESSER)
turn_start(6)
check(#launches == 1, "an answered dilemma is not offered again")

-- 2. the lost dilemma: it never drew, so it is never answered
turn_start(10); completed(LESSER)
check(#launches == 2, "turn 10 completion puts a dilemma up")
turn_start(11)
check(#launches == 3, "still queued a turn later: offered again")
turn_start(12)
check(#launches == 3, "offered twice and still unanswered: dropped, not offered every turn")
turn_start(13); completed(LESSER)
check(#launches == 4, "the next commission gets its dilemma (queue not wedged)")
answer(LESSER)

-- 3. a completion on the turn the head went up must not double it
turn_start(20); completed(LESSER); turn_start(20)
check(count(LESSER) == 5, "same-turn turn-start does not offer a head that just went up")
answer(LESSER)

-- 4. a save from before the recovery existed, already wedged on a head
saved["derpy_commission_queue"] = { [F] = { LESSER } }
saved["derpy_commission_launched"] = nil
reload()
local before = #launches
turn_start(30)
check(#launches == before + 1, "a wedged save from the old script is unstuck once")

-- 5. a gamble with nothing pending has nothing to offer: dropped, and the next rite goes up
saved["derpy_commission_queue"] = { [F] = { "derpy_chd_commission_binding", LESSER } }
saved["derpy_commission_launched"] = { [F] = { turn = 30, again = false } }
saved["derpy_commission_binding"] = {}
reload()
before = #launches
turn_start(40)
check(count("derpy_chd_commission_binding") == 0, "an empty gamble is never launched")
check(#launches == before + 1 and launches[#launches].key == LESSER,
	"the rite behind an empty gamble is offered instead")

print(fails == 0 and "PASS" or ("FAILED " .. fails))
os.exit(fails == 0 and 0 or 1)
'''


def run(lua_path):
    with tempfile.TemporaryDirectory() as d:
        h = os.path.join(d, "harness.lua")
        with open(h, "w", encoding="utf-8") as f:
            f.write(HARNESS)
        p = subprocess.run([LUA_EXE, h, lua_path], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def selftest(src):
    """Cut the recovery out of a copy and the harness must notice."""
    text = open(src, encoding="utf-8").read()
    cut, n = re.subn(r"\n\t\t\treoffer_stale_head\(faction\)\n", "\n\t\t\tlocal _ = faction\n", text)
    assert n == 1, "the call to reoffer_stale_head moved - update this selftest"
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "cut.lua")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(cut)
        code, out = run(p)
    assert code != 0 and "FAIL" in out, "harness passed with the recovery removed:\n" + out
    print("selftest ok: harness fails with the recovery removed")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src = args[0] if args else SHIPPED
    if "--selftest" in sys.argv:
        selftest(src)
        return 0
    code, out = run(src)
    print(out.rstrip())
    return code


if __name__ == "__main__":
    sys.exit(main())
