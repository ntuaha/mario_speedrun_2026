-- 在 BizHawk (NesHawk) 從開機播放反推的按鍵，只讀記憶體、不修改。MA_DIR=專案目錄 MA_SKIP=略過的開頭幀數
local dir, skip = os.getenv('MA_DIR'), tonumber(os.getenv('MA_SKIP') or '2')
local out = assert(io.open((os.getenv('MA_LOG') or dir .. '/data/bizhawk_' .. skip .. '.log'), 'w')); local function w(s) out:write(s .. '\n'); out:flush() end
local inp = {}; for l in io.lines((os.getenv('MA_IN') or dir .. '/data/final.txt')) do local a, b = l:match('(%x+) (%x+)'); inp[#inp + 1] = {tonumber(a, 16), tonumber(b, 16)} end
local names = {'Right', 'Left', 'Down', 'Up', 'Start', 'Select', 'B', 'A'}
local function pad(v, p, t) for i = 1, 8 do t['P' .. p .. ' ' .. names[i]] = math.floor(v / 2 ^ (i - 1)) % 2 == 1 end end
local f = 0; local function rd(a) return memory.read_u8(a, 'RAM') end
for _, a in ipairs({0x1804, 0x1917, 0x06FC, 0x82A0, 0x82EE, 0xDF15, 0xDE13}) do
  event.onmemoryexecute(function() if f > 3300 then w(string.format('exec $%04X 幀%d A%02X X%02X S%02X  $06FC=%02X %02X %02X  $1D=%02X $0772=%02X', a, f, emu.getregister('A'), emu.getregister('X'), emu.getregister('S'), rd(0x6fc), rd(0x6fd), rd(0x6fe), rd(0x1d), rd(0x772))) end end, a, 'x' .. a, 'System Bus') end
w('系統 ' .. emu.getsystemid() .. ' 核心 ' .. tostring(emu.getboardname and emu.getboardname()) .. ' ROM ' .. gameinfo.getromhash())
local ks = {}; for k in pairs(joypad.get()) do ks[#ks + 1] = k end; table.sort(ks); w('按鍵: ' .. table.concat(ks, ', '))
local last = ''
for i = skip + 1, (tonumber(os.getenv('MA_END')) or 7000) do
  f = i - 1; local t = {}; local k = inp[i] or {0, 0}; pad(k[1], 1, t); pad(k[2], 2, t); joypad.set(t); emu.frameadvance()
  local s = string.format('模式%d/%d 世界%d-%d', rd(0x770), rd(0x772), rd(0x75f) + 1, rd(0x75c) + 1); if s ~= last then w('幀' .. f .. ' ' .. s .. string.format(' x=%d', rd(0x6d) * 256 + rd(0x86))); last = s end
  if os.getenv('MA_SHOT') and f == 5550 then client.screenshot(os.getenv('MA_SHOT')) end
  if os.getenv('MA_SHOT2') and f == tonumber(os.getenv('MA_AT') or '4300') then client.screenshot(os.getenv('MA_SHOT2')) end
end
out:close(); client.exit()
