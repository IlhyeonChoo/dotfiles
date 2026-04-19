-- wezterm settings

local wezterm = require("wezterm")
local mycolors = require("color_preset")
local config = wezterm.config_builder and wezterm.config_builder() or {}
local act = wezterm.action
local mux = wezterm.mux
config.keys = {}
config.leader = { key = 'b', mods = "CTRL" } -- 리더(prefix)키 설정

--------------------------------------------------------------------------------------------
-- ssh 설정
--------------------------------------------------------------------------------------------
config.ssh_domains = {
	{
		name = "myser",
		remote_address = "myser",
		multiplexing = "WezTerm",
	},
}

--------------------------------------------------------------------------------------------
-- 기본 셀 설정
--------------------------------------------------------------------------------------------
-- config.default_prog = { "/bin/zsh", "-l" }

config.font = wezterm.font_with_fallback({
	{ family = "JetBrains Mono",           weight = "Bold" },
	{ family = "JetBrains Mono Nerd Font", weight = "Medium" },
	{ family = "Noto Color Emoji" },
})
-- config.font = wezterm.font(JetBrain Mono)

config.font_size = 13.0
config.line_height = 1.10
config.color_schemes = { MyPreset = mycolors }
--config.color_scheme = "MyPreset"
config.color_scheme = "Catppuccin Mocha"
local SOLID_LEFT_ARROW = wezterm.nerdfonts.pl_right_hard_divider
local SOLID_RIGHT_ARROW = wezterm.nerdfonts.pl_left_hard_divider

config.hide_tab_bar_if_only_one_tab = true
local function tab_title(tab_info)
  local title = tab_info.tab_title
  if title and #title > 0 then
    return title
  end
  return tab_info.active_pane.title
end

wezterm.on("format-tab-title", function(tab, tabs, panes, cfg, hover, max_width)
  local edge_background = "#1e1e2e"
  local background = "#181825"
  local foreground = "#a6adc8"

  if tab.is_active then
    background = "#313244"
    foreground = "#cdd6f4"
  elseif hover then
    background = "#45475a"
    foreground = "#cdd6f4"
  end

  local edge_foreground = background
  local title = tab_title(tab)
  title = wezterm.truncate_right(title, math.max(max_width - 2, 1))

  return {
    { Background = { Color = edge_background } },
    { Foreground = { Color = edge_foreground } },
    { Text = SOLID_LEFT_ARROW },
    { Background = { Color = background } },
    { Foreground = { Color = foreground } },
    { Text = " " .. title .. " " },
    { Background = { Color = edge_background } },
    { Foreground = { Color = edge_foreground } },
    { Text = SOLID_RIGHT_ARROW },
  }
end)

config.enable_scroll_bar = false
local dimmer = { brightness = 0.1 }
config.background = {
	{
		source = {
			--File = 'C:\\Users\\ilhyeonchu\\.config\\wezterm\\brightbackground1.png',
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\Surges.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\download62.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\11kana.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\download62.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\sui.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\hizuki2.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\hizuki3.png",
			--File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\105018363_p0.jpg",
			File = "C:\\Users\\ilhyeonchu\\.config\\wezterm\\寝2.png",
		},
		attachment = "Fixed",
		opacity = 0.85,
		hsb = dimmer,
	}
}
config.window_background_opacity = 0
config.win32_system_backdrop = "Acrylic"
config.window_decorations = "RESIZE"
config.window_frame = {
	active_titlebar_bg = 'rgba(0,0,0,0)',
	active_titlebar_fg = 'rgba(0,0,0,0)',
	active_titlebar_border_bottom = 'rgba(0,0,0,0)',
	inactive_titlebar_bg = 'rgba(0,0,0,0)',
	inactive_titlebar_fg = 'rgba(0,0,0,0)',
	inactive_titlebar_border_bottom = 'rgba(0,0,0,0)',
	button_bg = 'rgba(0,0,0,0)',
	button_fg = 'rgba(0,0,0,0)',
	button_hover_bg = 'rgba(0,0,0,0)',
	button_hover_fg = 'rgba(0,0,0,0)',
}

--------------------------------------------------------------------------------------------
-- util 함수
--------------------------------------------------------------------------------------------
-- 레이아웃에 맞춘 탭 생성 또는 포커싱

local function focus_or_create(tab_title, layout_fn)
	local wp = wezterm.mux.get_active_workspace()
	for _, win in ipairs(mux.get_workspace_windows(wp)) do
		for _, tab in ipairs(win:tabs()) do
			if tab:get_title() == tab_title then
				win:focus() -- 해당 윈도우로 이동
				win:activate_tab(tab) -- 해당 탭 포커스
				return
			end
		end
	end
	-- 없는 경우 새로운 탭 생성
	local tab, pane, win = mux.spawn_tab({
		workspace = wp,
		domain = mux.get_domain("myser"),
		cwd = pane and pane:get_current_working_dir() or nil,
	})
	tab:set_title(tab_title)
	if layout_fn then
		layout_fn(tab, pane, win)
	end
	win:focus()
end

-- ide layout
local function ide_layout(tab, root, win)
	local tree = root:split({ direction = "Left", size = 0.20 })
	local term = root:split({ direction = "Down", size = 0.25 })
	tree:send_text("lf\n") -- 좌측 파일 트리
	root:send_text("nvim\n") -- 중앙 nvim
	term:send_text("zsh\n") -- 하단 쉘
end

wezterm.on("activate-ide", function(window, pane)
	focus_or_create("ide", ide_layout)
end)
--------------------------------------------------------------------------------------------
-- 키 바인딩
--------------------------------------------------------------------------------------------
config.keys = {
	--[[ { key = "`", mods = "LEADER", action = act.SendKey({ key = "`" }) }, -- '`' 백틱 문자 입력
	-- 워크스테이션 변경
	{
		key = "1",
		mods = "LEADER",
		action = act.SwitchToWorkspace({
			name = "myser",
			spawn = { domain = { DomainName = "myser" } },
		}),
	},
	{
		key = "2",
		mods = "LEADER",
		action = act.SwitchToWorkspace({
			name = "progc",
			spawn = { domain = { DomainName = "myser" } },
		}),
	},
	{
		key = "3",
		mods = "LEADER",
		action = act.SwitchToWorkspace({
			name = "cg",
			spawn = {
				domain = { DomainName = "myser" },
			}
		}),
	}, ]]
	{ key = "9", mods = "LEADER",       action = act.EmitEvent("activate-ide") },
	{ key = "t", mods = "LEADER",       action = wezterm.action.SpawnTab("CurrentPaneDomain") },
	{ key = "q", mods = "LEADER",       action = wezterm.action.CloseCurrentTab({ confirm = true }) },
	{ key = "w", mods = "LEADER",		action = wezterm.action.CloseCurrentPane({ confirm = true }) },
	{ key = "h", mods = "LEADER",       action = wezterm.action.ActivatePaneDirection("Left") },
	{ key = "l", mods = "LEADER",       action = wezterm.action.ActivatePaneDirection("Right") },
	{ key = "k", mods = "LEADER",       action = wezterm.action.ActivatePaneDirection("Up") },
	{ key = "j", mods = "LEADER",       action = wezterm.action.ActivatePaneDirection("Down") },
	{ key = "H", mods = "LEADER|SHIFT", action = wezterm.action.AdjustPaneSize({ "Left", 5 }) },
	{ key = "L", mods = "LEADER|SHIFT", action = wezterm.action.AdjustPaneSize({ "Right", 5 }) },
	{ key = "K", mods = "LEADER|SHIFT", action = wezterm.action.AdjustPaneSize({ "Up", 5 }) },
	{ key = "J", mods = "LEADER|SHIFT", action = wezterm.action.AdjustPaneSize({ "Down", 5 }) },
	{ key = "z", mods = "LEADER",       action = wezterm.action.TogglePaneZoomState },
	{ key = "f", mods = "LEADER",       action = wezterm.action.ToggleFullScreen },
	{ key = "v", mods = "LEADER",       action = wezterm.action.SplitVertical({ domain = "CurrentPaneDomain" }) },
	{ key = "s", mods = "LEADER",       action = wezterm.action.SplitHorizontal({ domain = "CurrentPaneDomain" }) },
	{ key = "o", mods = "LEADER",       action = wezterm.action.ActivatePaneDirection("Next") },
}

config.scrollback_lines = 20000

return config
