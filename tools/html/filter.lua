-- Puts the blocks highlighted by export_html.py back in place of their markers,
-- and turns callouts and \minitoc into HTML.

local f = assert(io.open(os.getenv("YMIR_BLOCKS"), "r"))
local blocks = pandoc.json.decode(f:read("a"), false)
f:close()

local CALLOUTS = {
  ymirnote = "Note", ymirtip = "Tip", ymircaution = "Caution",
  ymirwarning = "Warning", ymirimportant = "Important",
}

local function Code(el)
  local key = el.text:match("^tok:(%d+)$")
  if key then
    return pandoc.RawInline("html", blocks.tok[key])
  end
  local num = el.text:match("^num:(.*)$")
  if num then
    return pandoc.Span({ pandoc.Str(num) }, { class = "num" })
  end
end

local function Para(el)
  local first = el.content[1]
  if not first or first.t ~= "Str" then
    return nil
  end
  local n = first.text:match("^YMIRLST(%d+)$")
  if not n then
    return nil
  end
  local lst = blocks.lst[tostring(tonumber(n))]
  local content = pandoc.List()
  local caption = pandoc.List()
  for k = 3, #el.content do
    caption:insert(el.content[k])
  end
  if #caption > 0 then
    content:insert(pandoc.Div({ pandoc.Plain(caption) }, { class = "lst-caption" }))
  end
  content:insert(pandoc.RawBlock("html", lst.html))
  return pandoc.Div(content, { id = lst.id, class = "listing" })
end

local function Div(el)
  local title = CALLOUTS[el.classes[1]]
  if title then
    local kind = el.classes[1]:sub(5)
    el.content:insert(1, pandoc.Div({ pandoc.Plain({ pandoc.Str(title) }) },
      { class = "callout-title" }))
    el.classes = { "callout", kind }
    return el
  end
end

-- An unlabelled heading gets its id from its title alone, without its number,
-- so that the id stays when the numbering changes.
local seen = {}
local function Header(el)
  if el.identifier:match("^num") then
    local title = pandoc.List()
    for _, inline in ipairs(el.content) do
      if not (inline.t == "Span" and inline.classes:includes("num")) then
        title:insert(inline)
      end
    end
    local id = pandoc.utils.stringify(title):lower():gsub("[^%w%s_-]", "")
      :gsub("^%s+", ""):gsub("%s+$", ""):gsub("%s+", "-")
    local base, n = id, 1
    while seen[id] do
      id = base .. "-" .. n
      n = n + 1
    end
    seen[id] = true
    el.identifier = id
    return el
  end
end

local function is_marker(b, text)
  return b.t == "Para" and #b.content == 1 and b.content[1].t == "Str"
    and b.content[1].text == text
end

-- A \minitoc lists the sections of its chapter, the headings of level 3 that
-- follow it before the next chapter or part.
local function Pandoc(doc)
  local bl = doc.blocks
  for i = 1, #bl do
    if is_marker(bl[i], "YMIRMINITOC") then
      local items = pandoc.List()
      for j = i + 1, #bl do
        local h = bl[j]
        if h.t == "Header" then
          if h.level <= 2 then
            break
          end
          if h.level == 3 then
            items:insert({ pandoc.Plain({ pandoc.Link(h.content, "#" .. h.identifier) }) })
          end
        end
      end
      if #items > 0 then
        bl[i] = pandoc.Div({ pandoc.BulletList(items) }, { class = "minitoc" })
      else
        bl[i] = pandoc.Plain({})
      end
    end
  end
  return doc
end

return {
  { Code = Code, Para = Para, Div = Div },
  { Header = Header },
  { Pandoc = Pandoc },
}
