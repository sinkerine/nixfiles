{ config, lib, pkgs, ... }:

with lib;
let
  cfg = config.my.programs.firefox;
  jsonFormat = pkgs.formats.json { };
in {
  options.my.programs.firefox = {
    enable = mkEnableOption "Firefox";
    package = mkOption {
      type = types.package;
      default = pkgs.firefox;
    };
    searchEngines = mkOption {
      type = with types;
        listOf (submodule {
          options.name = mkOption { type = types.str; };
          options.value =
            mkOption { type = with types; attrsOf jsonFormat.type; };
        });
      default = [ ];
      example = literalExpression ''
        [{
            name = "Github";
            value = {
                      urls = [{
                        template =
                          "https://github.com/search?q={searchTerms}&type=repositories";
                      }];
                      iconUpdateURL =
                        "https://github.githubassets.com/favicons/favicon.svg";
                      updateInterval = 24 * 60 * 60 * 1000; # every day
                      definedAliases = [ "@gh" ];
                    };
         }]
      '';
      description = "Search engines in order.";
    };
    searchEnginesOrderPrepend = mkOption {
      type = with types; listOf str;
      default = [ ];
      example = literalExpression ''
        ["google"]
      '';
    };
  };

  config = mkIf cfg.enable {
    programs.firefox = {
      enable = true;
      configPath = "${config.xdg.configHome}/mozilla/firefox";
      package = cfg.package;
      policies = {
        "3rdparty" = {
          Extensions = {
            "keepassxc-browser@keepassxc.org" = {
              settings = {
                redirectAllowance = 1;
                showLoginNotifications = false;
                sitePreferences = [
                  {
                    allowIframes = true;
                    ignore = "ignoreNothing";
                    improvedFieldDetection = false;
                    url = "https://*/*";
                    usernameOnly = false;
                  }
                  {
                    allowIframes = true;
                    ignore = "ignoreNothing";
                    improvedFieldDetection = false;
                    url = "http://*/*";
                    usernameOnly = false;
                  }
                ];
              };
            };
            "{3c078156-979c-498b-8990-85f7987dd929}" = {
              settings = {
                rmChildTabs = "all";
              };
            };
          };
        };
      };
      profiles.default = {
        id = 0;
        name = "default";
        userChrome = (builtins.readFile ./userChrome.css);
        userContent = (builtins.readFile ./userContent.css);
        settings = {
          "sidebar.backupState" = builtins.toJSON {
            command = "_3c078156-979c-498b-8990-85f7987dd929_-sidebar-action";
            panelOpen = true;
            panelWidth = 150;
            bookmarksExpandedFolders = [ ];
            launcherWidth = 55;
            launcherExpanded = false;
            launcherVisible = false;
          };
        };
        search = {
          force = true;
          default = "google-ai-mode";
          privateDefault = "google-ai-mode";
          engines = {
            "bing".metaData.hidden = true;
            "ebay".metaData.hidden = true;
            "ddg".metaData.hidden = true;
            "amazondotcom-us".metaData.hidden = true;
            "google".metaData.alias = "@gg";
            "google-ai-mode" = {
              name = "Google AI Mode";
              urls = [
                {
                  template =
                    "https://www.google.com/search?udm=50&q={searchTerms}";
                }
                {
                  type = "application/x-suggestions+json";
                  template =
                    "https://www.google.com/complete/search?client=firefox&q={searchTerms}";
                }
              ];
              icon = "https://www.google.com/favicon.ico";
              definedAliases = [ "@ai" ];
            };
            "wikipedia".metaData.alias = "@wiki";
          } // (builtins.listToAttrs cfg.searchEngines);
          order = cfg.searchEnginesOrderPrepend
            ++ (map (kv: kv.name) cfg.searchEngines);
        };
      };
    };
  };
}
