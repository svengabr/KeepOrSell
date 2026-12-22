-- Extends Scrap: whatever KeepOrSell classifies as junk (cheap trade goods, gear the class can never wear).
-- The other way round, Scrap's automatic (its filters, what it learned from sales, grey items) never takes
-- an item KeepOrSell keeps or sends to the auction house or to disenchanting. Uses Scrap's public API Scrap:IsJunk(id, bag, slot); the player's own list in Scrap
-- (Scrap.junk) takes precedence.
local _, ns = ...

local function ItemLink(id, bag, slot)
  if bag and slot and C_Container and C_Container.GetContainerItemLink then
    local link = C_Container.GetContainerItemLink(bag, slot)
    if link then return link end
  end
  return (select(2, C_Item.GetItemInfo(id)))
end

local function Location(bag, slot)
  if bag and slot and ItemLocation and ItemLocation.CreateFromBagAndSlot then
    return ItemLocation:CreateFromBagAndSlot(bag, slot)
  end
end

local function Verdict(id, bag, slot)
  return ns.Classify(id, ItemLink(id, bag, slot), Location(bag, slot))
end

function ns.ShouldScrap(id, bag, slot)
  return Verdict(id, bag, slot).kind == "junk"
end

function ns.HookScrap()
  if not (Scrap and Scrap.IsJunk) then return end
  local original = Scrap.IsJunk
  Scrap.IsJunk = function(self, id, ...)
    local junk = original(self, id, ...)
    -- explicitly marked as junk or not junk in Scrap by the player
    if not id or (self.junk and self.junk[id] ~= nil) then return junk end
    -- Scrap's automatic doesn't know what quests or professions need, nor what sells better at the
    -- auction house or as disenchanting materials (Scrap sells every grey item by default)
    if junk then
      local verdict = Verdict(id, ...)
      return not (ns.IsKeepVerdict(verdict) or verdict.kind == "ah" or verdict.kind == "disenchant")
    end
    if ns.ShouldScrap(id, ...) then return true end
    return junk
  end
  -- a new mark moves the item out of the AuctionHouse or Disenchant group (Classify.lua), or back
  if hooksecurefunc and Scrap.ToggleJunk then
    hooksecurefunc(Scrap, "ToggleJunk", function() ns.SettingsChanged() end)
  end
end
