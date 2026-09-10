% Get the name of the currently active Simulink model
modelName = bdroot;

% Check if a model is actually open
if isempty(modelName)
    disp("No Simulink model is currently open. Please open the ASHERAH model first by running ans_app.");
else
    disp("Model Name is: " + modelName);
    
    % Check if signal logging is globally enabled for the model
    isLoggingEnabled = get_param(modelName, "SignalLogging");
    disp("Global signal logging is: " + isLoggingEnabled);
end