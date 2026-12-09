-- Hints on what the player can do so KeepOrSell sorts better: open professions, rescan prices.
-- Shown as a small button in Baganator's bag window, otherwise once in chat after login.
local _, ns = ...
local L = ns.L

local PREFIX = "|cffffd200KeepOrSell:|r "

-- state: {auctionator, ledger (Forever Ledger), tsm, tsmOnly (option tsmOnly with TSM loaded), ahVisited, stale, open, unstacked, unopened = {names}}; open = bag slots of items to open,
-- unstacked = {{name, slots}} of items that don't stack (ns.UnstackedList). Returns a list of texts. Pure.
-- A missing price after a scan is no hint: nobody sells the item on the auction house.
function ns.CollectHints(state, db)
  local hints = {}
  if state.tsmOnly or not (state.auctionator or state.ledger) then
    -- with TSM alone (or as the only source) there are prices, just no scan or age to hint at
    if not state.tsm then table.insert(hints, L.HINT_NO_AUCTIONATOR) end
  elseif not state.ahVisited then
    table.insert(hints, L.HINT_NO_SCAN)
  elseif state.stale > 0 then
    table.insert(hints, L.HINT_STALE:format(db.maxAge, state.stale))
  end
  if state.open == 1 then
    table.insert(hints, L.HINT_OPEN_ONE)
  elseif (state.open or 0) > 1 then
    table.insert(hints, L.HINT_OPEN:format(state.open))
  end
  if state.unstacked and #state.unstacked > 0 then
    local names = {}
    for _, entry in ipairs(state.unstacked) do table.insert(names, L.HINT_UNSTACKED_ITEM:format(entry.slots, entry.name)) end
    table.insert(hints, L.HINT_UNSTACKED:format(table.concat(names, ", ")))
  end
  if db.profession and #state.unopened > 0 then
    table.insert(hints, L.HINT_PROFESSIONS:format(table.concat(state.unopened, ", ")))
  end
  return hints
end

-- counts = {[itemID] = {name, slots}}; returns the items in more than one slot, most slots first. Pure.
function ns.UnstackedList(counts)
  local list = {}
  for _, entry in pairs(counts) do
    if entry.slots > 1 then table.insert(list, entry) end
  end
  table.sort(list, function(a, b)
    if a.slots ~= b.slots then return a.slots > b.slots end
    return (a.name or "") < (b.name or "")
  end)
  return list
end

-- bags 0 to NUM_BAG_SLOTS plus the reagent bag behind them (bag 5 on Forever)
local BAGS = NUM_TOTAL_EQUIPPED_BAG_SLOTS or NUM_BAG_SLOTS or 4

-- Items the player carries on purpose (Soul Shards, tools, keep marks): their slots are no surprise
local CARRIED = {classitem = true, tool = true, kept = true}

-- Counts bag items that stay only because their auction price is too old, items to open and slots of items
-- that don't stack (items to open have their own hint, items carried on purpose get none)
local function CountBags()
  local stale, open, unstacked = 0, 0, {}
  if not (C_Container and C_Container.GetContainerItemInfo) then return stale, open, unstacked end
  for bag = 0, BAGS do
    for slot = 1, C_Container.GetContainerNumSlots(bag) do
      local info = C_Container.GetContainerItemInfo(bag, slot)
      if info and info.itemID then
        local location = ItemLocation and ItemLocation:CreateFromBagAndSlot(bag, slot)
        local verdict = ns.Classify(info.itemID, info.hyperlink, location)
        if verdict.needsPrice and verdict.priceReason == "stale" then stale = stale + 1 end
        if verdict.kind == "open" then
          open = open + 1
        elseif not CARRIED[verdict.reason] and ns.IsUnstackable(info.itemID) then
          local entry = unstacked[info.itemID]
          if not entry then
            local name = info.itemName or (C_Item.GetItemNameByID and C_Item.GetItemNameByID(info.itemID))
            entry = {name = name or "?", slots = 0}
            unstacked[info.itemID] = entry
          end
          entry.slots = entry.slots + 1
        end
      end
    end
  end
  return stale, open, ns.UnstackedList(unstacked)
end

function ns.GetHints()
  local stale, open, unstacked = CountBags()
  return ns.CollectHints({
    auctionator = Auctionator and Auctionator.API and Auctionator.API.v1 and true or false,
    ledger = ns.HasForeverLedger ~= nil and ns.HasForeverLedger(),
    tsm = TSM_API and TSM_API.GetCustomPriceValue and true or false,
    tsmOnly = ns.TSMOnly ~= nil and ns.TSMOnly(),
    ahVisited = KeepOrSellDB.ahVisited == true,
    stale = stale,
    open = open,
    unstacked = unstacked,
    unopened = ns.UnopenedProfessions(),
  }, KeepOrSellDB)
end

local button

local function ShowTooltip(self)
  GameTooltip:SetOwner(self, "ANCHOR_TOP")
  GameTooltip:SetText("KeepOrSell")
  for _, hint in ipairs(self.hints or {}) do GameTooltip:AddLine(hint, 1, 1, 1, true) end
  GameTooltip:AddLine(ns.IsSetupComplete() and L.HINT_CLICK or L.HINT_CLICK_SETUP, 0.6, 0.6, 0.6, true)
  GameTooltip:Show()
end

local function CreateButton()
  local frame = CreateFrame("Button", nil, UIParent)
  frame:SetSize(20, 20)
  frame.Icon = frame:CreateTexture(nil, "ARTWORK")
  frame.Icon:SetTexture("Interface\\DialogFrame\\UI-Dialog-Icon-AlertNew")
  frame.Icon:SetSize(18, 18)
  frame.Icon:SetPoint("LEFT")
  frame.Text = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
  frame.Text:SetPoint("LEFT", frame.Icon, "RIGHT", 2, 0)
  frame:SetScript("OnEnter", ShowTooltip)
  frame:SetScript("OnLeave", function() GameTooltip:Hide() end)
  -- leads to the setup while required steps are open, otherwise to the options
  frame:SetScript("OnClick", function()
    if ns.IsSetupComplete() then ns.OpenOptions() else ns.ShowSetup() end
  end)
  frame:Hide()
  return frame
end

-- Adds the button to Baganator's bag window; false when Baganator can't take it
function ns.RegisterHints()
  local api = Baganator and Baganator.API
  if not (api and api.RegisterRegion and api.RequestLayoutUpdate) then return false end
  button = CreateButton()
  api.RegisterRegion("KeepOrSell", "keeporsell-hints", "backpack", "bottom_left", button)
  return true
end

function ns.UpdateHints()
  if not button then return end
  local hints = KeepOrSellDB.hints and ns.GetHints() or {}
  button.hints = hints
  local shown = #hints > 0
  if shown == button:IsShown() and #hints == button.count then return end -- no relayout needed
  button.count = #hints
  button.Text:SetText(L.HINT_COUNT:format(#hints))
  -- a hidden region still takes its width in Baganator's row
  button:SetWidth(shown and (22 + button.Text:GetStringWidth()) or 1)
  button:SetShown(shown)
  Baganator.API.RequestLayoutUpdate()
end

function ns.PrintHints()
  if not KeepOrSellDB.hints then return end
  for _, hint in ipairs(ns.GetHints()) do print(PREFIX .. hint) end
end
