const screens = {
  home: { title: "相册首页", hint: "打开「相簿」，再找「最近删除」。", actions: [["打开相簿", "albums"], ["打开收藏", "favorites"]] },
  albums: { title: "相簿", hint: "在当前列表选择「最近删除」。", actions: [["最近删除", "deleted"], ["收藏", "favorites"], ["返回首页", "home"]] },
  favorites: { title: "收藏", hint: "这里是「收藏」。选择「回到相簿」，再打开「最近删除」。", actions: [["回到相簿", "albums"]] },
  deleted: { title: "最近删除", hint: "选择「公园合影」，查看恢复选项。", actions: [["公园合影", "photo"], ["回到相簿", "albums"]] },
  photo: { title: "公园合影", hint: "确认这是要找的照片，再选择「恢复照片」。", actions: [["恢复照片", "done"], ["返回最近删除", "deleted"]] },
  done: { title: "照片已恢复", hint: "任务完成。你可以切换提示方式再试一次。", actions: [] },
};

const byId = (id) => document.getElementById(id);
let page, steps, mistakes, requests;
function render(moveFocus = false) {
  const screen = screens[page];
  byId("screen-title").textContent = screen.title;
  byId("screen").replaceChildren(...screen.actions.map(([label, next], index) => {
    const button = document.createElement("button");
    button.textContent = label;
    if (index === 0) button.className = "primary";
    button.onclick = () => {
      steps++;
      if (next === "favorites") mistakes++;
      page = next;
      byId("hint").textContent = "需要时可以查看提示。";
      render(true);
    };
    return button;
  }));
  byId("stats").textContent = `操作 ${steps} 步 · 误入 ${mistakes} 次 · 看提示 ${requests} 次 · ${page === "done" ? "已完成" : "未完成"}`;
  if (moveFocus) byId("screen-title").focus();
}
function start(at = "home", focus = true) {
  page = at;
  steps = requests = 0;
  mistakes = at === "favorites" ? 1 : 0;
  byId("hint").textContent = "需要时可以查看提示。";
  render(focus);
}
byId("help").onclick = () => {
  requests++;
  byId("hint").textContent = byId("mode").value === "context"
    ? screens[page].hint
    : "从首页打开相簿 → 最近删除 → 公园合影 → 恢复照片。";
  render();
};
byId("reset").onclick = () => start();
byId("wrong").onclick = () => start("favorites");
byId("mode").onchange = () => start("home", false);
start("home", false);
