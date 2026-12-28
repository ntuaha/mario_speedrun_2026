-- BizHawk (NesHawk) 從開機播放按鍵檔，只讀記憶體。最後一個非零按鍵之後手把全放開
local dir = os.getenv('MA_DIR'); local out = assert(io.open(os.getenv('MA_LOG'), 'w')); local function w(s) out:write(s .. '\n'); out:flush() end
local inp, lastkey = {}, 0; for l in io.lines(os.getenv('MA_IN')) do local a, b = l:match('(%x+) (%x+)'); inp[#inp + 1] = {tonumber(a, 16), tonumber(b, 16)}; if a .. b ~= '0000' then lastkey = #inp - 1 end end
local names = {'Right', 'Left', 'Down', 'Up', 'Start', 'Select', 'B', 'A'}; local function rd(a) return memory.read_u8(a, 'RAM') end
local function hex(a, n) local t = {}; for i = 0, n - 1 do t[#t + 1] = string.format('%02x', rd(a + i)) end return table.concat(t) end
w('核心 ' .. tostring(emu.getboardname and emu.getboardname()) .. ' ROM ' .. gameinfo.getromhash() .. ' 最後按鍵第 ' .. lastkey .. ' 幀')
local last, tr = '', {}
for i = 2, tonumber(os.getenv('MA_END')) do
  local f = i - 1; local k = inp[i] or {0, 0}; local t = {}
  for p = 1, 2 do for q = 1, 8 do t['P' .. p .. ' ' .. names[q]] = math.floor(k[p] / 2 ^ (q - 1)) % 2 == 1 end end
  joypad.set(t); emu.frameadvance(); local x = rd(0x6d) * 256 + rd(0x86)
  local s = string.format('模式%02x/%d 世界%d-%d 動作%d', rd(0x770), rd(0x772), rd(0x75f) + 1, rd(0x75c) + 1, rd(0x0e)); if s ~= last then w('幀' .. f .. ' ' .. s .. ' x=' .. x .. ' 時間' .. rd(0x7f8) .. rd(0x7f9) .. rd(0x7fa)); last = s end
  if f == lastkey + 2 then w('RAM $0160 ' .. hex(0x160, 128)); w('RAM $07CB ' .. hex(0x7cb, 12)) end
  if f >= (tonumber(os.getenv('MA_D0') or '99999')) and f <= (tonumber(os.getenv('MA_D1') or '0')) then w('d' .. f .. ' ' .. hex(0xa9, 87) .. ' ' .. hex(0x6fc, 2) .. string.format(' %02x%02x', inp[i][1], inp[i][2]) .. string.format(' PC%04X', emu.getregister('PC'))) end
  if f > lastkey and f % 20 == 0 then tr[#tr + 1] = f .. ':' .. x .. ',' .. rd(0xce) .. ',' .. rd(0x6fc) end
end
w('軌跡 ' .. table.concat(tr, ' ')); out:close(); client.exit()
