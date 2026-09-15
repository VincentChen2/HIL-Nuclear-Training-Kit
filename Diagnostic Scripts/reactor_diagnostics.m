% REACTOR_DIAGNOSTICS List nonvirtual blocks inside the RX CORE subsystem.
%
%   Walks the RX CORE subsystem of the currently open Simulink model (via
%   bdroot) and prints two lists:
%
%       1. Nonvirtual blocks (Gains, Sums, Integrators, etc.), filtering
%          out routing and organizational blocks like From, Goto, Mux, and
%          SubSystem.
%       2. Blocks whose names contain power-related keywords: Power, Pwr,
%          Flux, Neutron, Q, Thermal, Fission.
%
%   Useful for tracing a signal back to the block that actually computes
%   it. Assumes the standard ASHERAH path structure:
%       <model>/Asherah NPP/PRIMARY/RX/RX CORE
%
%   Prerequisites:
%       A Simulink model must be open in the current session, and its
%       structure must match the path above.
%
%   See also DATASTREAM_DIAGNOSTICS.

%% Model Name and Path
modelName = bdroot;
corePath = [modelName '/Asherah NPP/PRIMARY/RX/RX CORE'];

disp("=== NONVIRTUAL BLOCKS INSIDE RX CORE ===");
disp("Looking for blocks that actually calculate values (Gain, Sum, Product, etc.)");
disp(" ");

allBlocks = find_system(corePath, 'LookUnderMasks', 'all', ...
    'FollowLinks', 'on', 'Type', 'Block');

% Virtual block types to ignore
virtualTypes = {'SubSystem', 'From', 'Goto', 'Inport', 'Outport', 'Mux', ...
    'Demux', 'Bus Creator', 'Bus Selector', 'Terminator', 'Ground', ...
    'Clock', 'Digital Clock', 'Display', 'Scope', 'To Workspace', ...
    'To File', 'Stop', 'Pause', 'Hit Crossing', 'Enable', 'Trigger', ...
    'ActionPort', 'SwitchCase', 'If', 'Merge', 'MultiPortSwitch', ...
    'Data Store Memory', 'Data Store Read', 'Data Store Write', ...
    'Function-Call Generator', 'Function-Call Split', 'Function-Call Subsystem', ...
    'Variant Subsystem', 'Configurable Subsystem'};

count = 0;
for i = 1:numel(allBlocks)
    bt = get_param(allBlocks{i}, 'BlockType');
    if ~ismember(bt, virtualTypes)
        count = count + 1;
        fprintf("[%s]  %s\n", bt, allBlocks{i});
    end
end

if count == 0
    disp("No nonvirtual blocks found.");
end

disp(" ");
disp("=== LOOKING FOR POWER-RELATED BLOCKS ===");
powerTerms = {'Power', 'Pwr', 'Flux', 'Neutron', 'Q', 'Thermal', 'Fission'};
for k = 1:numel(powerTerms)
    term = powerTerms{k};
    hits = find_system(corePath, ...
        'RegExp', 'on', ...
        'LookUnderMasks', 'all', ...
        'FollowLinks', 'on', ...
        'Type', 'Block', ...
        'Name', ['(?i).*' term '.*']);
    if ~isempty(hits)
        fprintf("\n--- Matches for '%s' ---\n", term);
        for i = 1:numel(hits)
            fprintf("   [%s]  %s\n", get_param(hits{i}, 'BlockType'), hits{i});
        end
    end
end