%% Model Name
modelName = bdroot;
if isempty(modelName)
    error("No Simulink model open.");
end

nppBlock = [modelName '/Asherah NPP'];

%% Lists the immediate children of the NPP block
disp("=== CHILDREN OF 'Asherah NPP' ===");
children = find_system(nppBlock, 'SearchDepth', 1, 'Type', 'Block');
for i = 1:numel(children)
    disp("   " + children{i});
end

%% Broader, case-insensitive search for primary side / reactor power
disp(" ");
disp("=== SEARCHING FOR PRIMARY / REACTOR / POWER / FLUX ===");
% Insert more keywords below:
terms = {'PRIMARY', 'RCS', 'Core', 'Reactor', 'Neutron', 'Flux', 'Power', 'Thermal', 'NSSS'};
for k = 1:numel(terms)
    t = terms{k};
    hits = find_system(modelName, 'RegExp', 'on', 'LookUnderMasks', 'all', ...
        'FollowLinks', 'on', 'Type', 'Block', 'Name', ['(?i).*' t '.*']);
    if ~isempty(hits)
        fprintf("\n--- '%s' (%d hits) ---\n", t, numel(hits));
        % Hit Limit (Currently 20 but you guys can change this if you want more variables)
        for i = 1:min(numel(hits), 20)
            fprintf("   %s\n", hits{i});
        end
        if numel(hits) > 20
            fprintf("   ... and %d more\n", numel(hits) - 20);
        end
    end
end