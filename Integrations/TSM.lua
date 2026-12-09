-- Auction prices from TradeSkillMaster's public API: a fallback when Auctionator has none, or the only
-- source with the option tsmOnly.
local _, ns = ...

-- lowest current buyout like Auctionator, otherwise TSM's market value
local PRICE = "first(DBMinBuyout, DBMarket)"

local function HasAPI()
  return TSM_API ~= nil and TSM_API.GetCustomPriceValue ~= nil and TSM_API.ToItemString ~= nil
end

-- copper or nil for a TSM item string
local function Lookup(itemString)
  local found, price = pcall(TSM_API.GetCustomPriceValue, PRICE, itemString)
  if not (found and type(price) == "number" and price > 0) then return nil end
  return price
end

-- copper or nil; nil without TSM, without data for this realm or when TSM raises
function ns.GetTSMPrice(itemLink)
  if not (itemLink and HasAPI()) then return nil end
  local ok, itemString = pcall(TSM_API.ToItemString, itemLink)
  if not (ok and itemString) then return nil end
  return Lookup(itemString)
end

-- the same by item ID ("i:<id>" is TSM's item string of a plain item)
function ns.GetTSMPriceByID(itemID)
  if not (itemID and HasAPI()) then return nil end
  return Lookup("i:" .. itemID)
end

-- true when the player wants TSM as the only auction price source and TSM is there; without TSM the option
-- does nothing, so the other sources still work
function ns.TSMOnly()
  return KeepOrSellDB ~= nil and KeepOrSellDB.tsmOnly == true and HasAPI()
end
