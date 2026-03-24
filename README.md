# Feishu Progress Writer 技能

这是一个面向 Codex 的 Feishu 进度写入技能，用于把当前线程中的项目开发进度整理、预览，并写入到 Feishu wiki 绑定的云文档中。

## 前置条件

首次使用前，请先确认以下条件已经满足：

- 已创建可用的 Feishu 应用，并拿到 `app_id` 与 `app_secret`
- 该应用已开通访问 wiki / docx 所需的 API 权限
- 目标 Feishu wiki 云文档已对该应用授予访问权限
- 安装完成后，建议重启一次 Codex，让新技能在新会话中稳定可见

## 安装

在仓库根目录执行：

```bash
python3 skill-src/feishu-progress-writer/scripts/install_skill.py
```

该命令会把完整 skill 安装到：

`~/.codex/skills/feishu-progress-writer`

安装后的目录包含：

- `SKILL.md`
- `scripts/`
- `references/`
- `agents/`

这里的安装目录是给 Codex 消费的产物目录，不是源码目录。真正的开发源文件仍然在当前仓库里。

安装完成后，建议重启 Codex，使新会话能稳定发现这个技能。

## 初始化运行态文件

安装 skill 后，继续执行下面的命令初始化运行态文件：

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/init_runtime.py
```

这一步会创建或保留下面这些运行态文件：

- `~/.codex/feishu-progress-writer/config.json`
- `~/.codex/feishu-progress-writer/projects.json`
- `~/.codex/feishu-progress-writer/sync_history.json`
- `~/.codex/feishu-progress-writer/thread_targets.json`

然后编辑：

- `~/.codex/feishu-progress-writer/config.json`

如果你希望预先配置项目映射，也可以补充：

- `~/.codex/feishu-progress-writer/projects.json`

## 运行态说明

这个 skill 的运行态数据位于安装包目录之外，默认放在：

- `~/.codex/feishu-progress-writer/config.json`
- `~/.codex/feishu-progress-writer/projects.json`
- `~/.codex/feishu-progress-writer/sync_history.json`
- `~/.codex/feishu-progress-writer/thread_targets.json`

安装包内自带的示例文件位于：

- `~/.codex/skills/feishu-progress-writer/references/examples/feishu_progress_writer.example.json`
- `~/.codex/skills/feishu-progress-writer/references/examples/projects.example.json`

如果你想手动初始化，也可以把这些示例复制到 `~/.codex/feishu-progress-writer/`，并重命名为：

- `config.json`
- `projects.json`

不过通常不需要手动复制，因为 `init_runtime.py` 会自动使用这些 packaged examples。

## 目标文档复用

在同一个 Codex 线程中：

- 第一次调用时，提供一个 Feishu `wiki` 链接，或者提供一个已保存的项目名即可
- 只要有一次成功的 `preview` 或 `write`，当前线程解析出的目标文档就会被写入 `thread_targets.json`
- 之后在同一线程中，可以省略链接和项目名，skill 会自动复用这个线程最近一次的目标文档

跨线程时：

- 复用主要依赖 `projects.json`
- 所以如果你希望跨线程也稳定复用，最好为项目维护一个固定的 `project_name`

## 开发工作流

开发时请修改仓库源码目录中的文件：

- `feishu-progress-skill/skill-src/feishu-progress-writer/...`

修改源码后，重新执行安装命令，把最新内容复制到 Codex：

```bash
python3 skill-src/feishu-progress-writer/scripts/install_skill.py
```

如果你改动了 packaged examples，或者运行态初始化逻辑有变动，再额外执行一次：

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/init_runtime.py
```

不要把 `~/.codex/skills/feishu-progress-writer` 当成开发源目录。这个目录会在每次重新安装时被覆盖。

## 快速验证

完成配置后，一个典型的预览命令如下：

```bash
python3 ~/.codex/skills/feishu-progress-writer/scripts/feishu_progress_writer.py preview \
  --wiki-url 'https://example.feishu.cn/wiki/...' \
  --stage-title '阶段名称' \
  --draft-json /path/to/draft.json
```
