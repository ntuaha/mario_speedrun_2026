-- 在 BizHawk (NesHawk) 從開機播放反推的按鍵，只讀記憶體、不修改。MA_DIR=專案目錄 MA_SKIP=略過的開頭幀數
local dir, skip = os.getenv('MA_DIR'), tonumber(os.getenv('MA_SKIP') or '2')
local out = assert(io.open((os.getenv('MA_LOG') or dir .. '/data/bizhawk_' .. skip .. '.log'), 'w')); local function w(s) out:write(s .. '\n'); out:flush() end
local inp = {}; for l in io.lines((os.getenv('MA_IN') or dir .. '/data/final.txt')) do local a, b = l:match('(%x+) (%x+)'); inp[#inp + 1] = {tonumber(a, 16), tonumber(b, 16)} end
local names = {'Right', 'Left', 'Down', 'Up', 'Start', 'Select', 'B', 'A'}
local function pad(v, p, t) for i = 1, 8 do t['P' .. p .. ' ' .. names[i]] = math.floor(v / 2 ^ (i - 1)) % 2 == 1 end end
local f = 0; local function rd(a) return memory.read_u8(a, 'RAM') end
for _, a in ipairs({0x0090, 0x0099, 0x04C9, 0x82A0, 0x82E1}) do
  event.onmemoryexecute(function() if f > 5000 then w(string.format('exec $%04X 幀%d A%02X X%02X S%02X  $0099=%02X%02X%02X  $074A=%02X%02X', a, f, emu.getregister('A'), emu.getregister('X'), emu.getregister('S'), rd(0x99), rd(0x9a), rd(0x9b), rd(0x74a), rd(0x74b))) end end, a, 'x' .. a, 'System Bus') end
w('系統 ' .. emu.getsystemid() .. ' 核心 ' .. tostring(emu.getboardname and emu.getboardname()) .. ' ROM ' .. gameinfo.getromhash())
local ks = {}; for k in pairs(joypad.get()) do ks[#ks + 1] = k end; table.sort(ks); w('按鍵: ' .. table.concat(ks, ', '))
local last = ''
for i = skip + 1, (tonumber(os.getenv('MA_END')) or 7000) do
  f = i - 1; local t = {}; local k = inp[i] or {0, 0}; pad(k[1], 1, t); pad(k[2], 2, t); joypad.set(t); emu.frameadvance()
  local s = string.format('模式%d/%d 世界%d-%d', rd(0x770), rd(0x772), rd(0x75f) + 1, rd(0x75c) + 1); if s ~= last then w('幀' .. f .. ' ' .. s .. string.format(' x=%d', rd(0x6d) * 256 + rd(0x86))); last = s end
  if os.getenv('MA_SHOT') and f == 5550 then client.screenshot(os.getenv('MA_SHOT')) end
  if f == 5700 or f == 6990 or f == 5325 then client.screenshot(dir .. '/data/bizhawk_' .. skip .. '_' .. f .. '.png') end
  if f == 4760 or f == 5312 then w(string.format('幀%d $0340=%02X $0398=%02X 火球X=%02X', f, rd(0x340), rd(0x398), rd(0x3af))) end
end
out:close(); client.exit()
