-- Puts the blocks highlighted by export_html.py back in place of their markers,
-- turns callouts and \minitoc into HTML, and lists the chapters of each part.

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
  local ex = el.text:match("^ex:(.*)$")
  if ex then
    return pandoc.Span({ pandoc.Str("Exercise " .. ex) }, { class = "exercise", ["data-n"] = ex })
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

-- An unlabelled heading gets its id from its chapter and its title alone,
-- without its number, so that the id (and the page named after it) stays when
-- the numbering changes: the Exercises of chapter records is records-exercises.
local seen, chapter = {}, ""
local function slug(inlines)
  local title = pandoc.List()
  for _, inline in ipairs(inlines) do
    if not (inline.t == "Span" and inline.classes:includes("num")) then
      title:insert(inline)
    end
  end
  return (pandoc.utils.stringify(title):lower():gsub("[^%w%s_-]", "")
    :gsub("^%s+", ""):gsub("%s+$", ""):gsub("%s+", "-"))
end

local function Header(el)
  if el.level <= 2 then
    chapter = el.identifier:match("^chap%-(.*)$") or ""
    if not el.identifier:match("^num") then
      return nil
    end
  elseif el.identifier:match("^sec%-") then
    return nil
  end
  local id = slug(el.content)
  if el.level > 2 and chapter ~= "" then
    id = chapter .. "-" .. id
  end
  local base, n = id, 1
  while seen[id] do
    id = base .. "-" .. n
    n = n + 1
  end
  seen[id] = true
  el.identifier = id
  return el
end

local function is_marker(b, text)
  return b.t == "Para" and #b.content == 1 and b.content[1].t == "Str"
    and b.content[1].text == text
end

-- The number of the exercise a block opens, if it starts with \exercise.
local function exercise_of(b)
  if (b.t == "Para" or b.t == "Plain") and b.content[1] and b.content[1].t == "Span"
      and b.content[1].classes:includes("exercise") then
    return b.content[1].attributes["data-n"]
  end
end

local function titled(b, title)
  return b.t == "Header" and b.level >= 3 and pandoc.utils.stringify(b.content) == title
end

-- Splits blocks at each \exercise: the blocks before the first one, the
-- numbers in order, and the blocks of each number.
local function by_exercise(blocks)
  local lead, order, groups, cur = pandoc.List(), pandoc.List(), {}, nil
  for _, b in ipairs(blocks) do
    local n = exercise_of(b)
    if n then
      cur = n
      order:insert(n)
      groups[n] = pandoc.List()
    end
    if cur then
      groups[cur]:insert(b)
    else
      lead:insert(b)
    end
  end
  return lead, order, groups
end

-- A solution without its \exercise lead-in, folded under "Solution N".
local function spoiler(n, blocks)
  local out = pandoc.List({ pandoc.RawBlock("html",
    '<details class="solution"><summary>Solution ' .. n .. "</summary>") })
  for k, b in ipairs(blocks) do
    if k == 1 then
      local rest = pandoc.List()
      for j = 2, #b.content do
        rest:insert(b.content[j])
      end
      while rest[1] and (rest[1].t == "Space" or rest[1].t == "SoftBreak") do
        rest:remove(1)
      end
      if #rest > 0 then
        b.content = rest
        out:insert(b)
      end
    else
      out:insert(b)
    end
  end
  out:insert(pandoc.RawBlock("html", "</details>"))
  return out
end

-- The Solutions section of a chapter is merged into its Exercises section:
-- each solution follows its exercise, folded.
local function solutions(bl)
  local out, i = pandoc.List(), 1
  while i <= #bl do
    local b = bl[i]
    out:insert(b)
    i = i + 1
    if titled(b, "Exercises") then
      local exercises, solved = pandoc.List(), pandoc.List()
      while i <= #bl and not (bl[i].t == "Header" and bl[i].level <= b.level) do
        exercises:insert(bl[i])
        i = i + 1
      end
      if i <= #bl and titled(bl[i], "Solutions") and bl[i].level == b.level then
        i = i + 1
        while i <= #bl and not (bl[i].t == "Header" and bl[i].level <= b.level) do
          solved:insert(bl[i])
          i = i + 1
        end
      end
      local lead, order, groups = by_exercise(exercises)
      local slead, sorder, sgroups = by_exercise(solved)
      out:extend(lead)
      for _, n in ipairs(order) do
        out:extend(groups[n])
        if sgroups[n] then
          out:extend(spoiler(n, sgroups[n]))
          sgroups[n] = nil
        end
      end
      out:extend(slead)
      for _, n in ipairs(sorder) do
        if sgroups[n] then
          out:extend(spoiler(n, sgroups[n]))
        end
      end
    end
  end
  return out
end

-- Follows the heading of each part with the list of its chapters and their
-- sections: a part has no text of its own.
local function part_tocs(bl)
  local out = pandoc.List()
  for i, b in ipairs(bl) do
    out:insert(b)
    if b.t == "Header" and b.level == 1 then
      local chapters = pandoc.List()
      for j = i + 1, #bl do
        local h = bl[j]
        if h.t == "Header" then
          if h.level == 1 then
            break
          end
          local link = pandoc.Plain({ pandoc.Link(h.content, "#" .. h.identifier) })
          if h.level == 2 then
            chapters:insert({ link, sections = pandoc.List() })
          elseif h.level == 3 and #chapters > 0 then
            chapters[#chapters].sections:insert({ link })
          end
        end
      end
      local items = chapters:map(function(c)
        return #c.sections > 0 and { c[1], pandoc.BulletList(c.sections) } or { c[1] }
      end)
      if #items > 0 then
        out:insert(pandoc.Div({ pandoc.BulletList(items) }, { class = "part-toc" }))
      end
    end
  end
  return out
end

-- A \minitoc lists the sections of its chapter, the headings of level 3 that
-- follow it before the next chapter or part.
local function Pandoc(doc)
  local bl = solutions(doc.blocks)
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
  doc.blocks = part_tocs(bl)
  return doc
end

return {
  { Code = Code, Para = Para, Div = Div },
  { Header = Header },
  { Pandoc = Pandoc },
}
