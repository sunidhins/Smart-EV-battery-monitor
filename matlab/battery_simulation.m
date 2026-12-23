% Smart EV Battery Simulation - exports the canonical Python BMS CSV schema.
clc; clear; close all;

t = (0:10:3590)';                 % seconds; one hour at 10-second intervals
I = 2.0 + 0.35*sin(t/180) + 0.15*cos(t/75); % discharge current (A)
capacity_Ah = 2.5;
soc = max(0, 100 - cumtrapz(t, I)/(capacity_Ah*3600)*100);
V = 3.0 + 1.2*soc/100 - I*0.025 + 0.015*sin(t/35);
Temp = 25 + 2.5*(1-exp(-t/900)) + 0.4*sin(t/120);

% Demonstration anomalies for exercising threshold diagnostics.
Temp(t >= 1200 & t < 1260) = 47;
V(t >= 2400 & t < 2460) = 2.85;
V(t >= 600 & t < 630) = 4.25;

battery_data = table(t, V, I, Temp, soc, ...
    'VariableNames', {'Time_s','Voltage_V','Current_A','Temperature_C','SOC_percent'});
output_file = fullfile(fileparts(mfilename('fullpath')), 'battery_data.csv');
writetable(battery_data, output_file);
fprintf('battery_data.csv generated successfully: %s\n', output_file);

figure;
subplot(4,1,1); plot(t,V); yline(3.0,'--'); grid on; title('Battery Voltage');
ylabel('Voltage (V)');
subplot(4,1,2); plot(t,I); grid on; title('Battery Current');
ylabel('Current (A)');
subplot(4,1,3); plot(t,Temp); yline(45,'--'); grid on; title('Battery Temperature');
ylabel('Temperature (°C)');
subplot(4,1,4); plot(t,soc); yline(20,'--'); grid on; title('State of Charge');
ylabel('SOC (%)'); xlabel('Time (s)');