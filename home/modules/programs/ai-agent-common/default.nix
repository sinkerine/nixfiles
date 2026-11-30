{
  config,
  lib,
  pkgs,
  ...
}:
with lib;
let
  cfg = config.my.programs.ai-agent-common;
  agentsTemplate = builtins.readFile ./agents-template.md;
  agentsDelivery = builtins.readFile ./agents-delivery.md;
  fullAgentsTemplate = agentsTemplate + "\n" + agentsDelivery;
in
{
  options.my.programs.ai-agent-common = {
    enable = mkEnableOption "AI agent common configuration";
  };

  config = mkIf cfg.enable {
    my.programs.qex.enable = mkDefault true;
    home.file.".codex/AGENTS.md".text = fullAgentsTemplate;
    home.file.".claude/CLAUDE.md".text = fullAgentsTemplate;
    home.file.".pi/agent/AGENTS.md" = mkIf config.my.programs.pi-coding-agent.enable {
      text = agentsTemplate + builtins.readFile ./pi-agents-extra.md;
    };
  };
}
