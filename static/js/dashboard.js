document.addEventListener('DOMContentLoaded', () => {
    // 1. Chart.js Setup
    const ctx = document.getElementById('energyChart').getContext('2d');
    let energyChart = null;

    function initChart(labels, consumedData, savedData) {
        // Resolve themes
        const isDark = document.body.getAttribute('data-theme') === 'dark';
        const gridColor = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(15, 76, 129, 0.08)';
        const labelColor = isDark ? '#94a3b8' : '#64748b';
        
        energyChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Consumed (kWh)',
                        data: consumedData,
                        backgroundColor: '#1d72b8',
                        borderColor: '#0f4c81',
                        borderWidth: 1,
                        borderRadius: 6
                    },
                    {
                        label: 'Saved (kWh)',
                        data: savedData,
                        backgroundColor: '#00d2ff',
                        borderColor: '#0072ff',
                        borderWidth: 1,
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            color: labelColor,
                            font: { family: 'Outfit', size: 12 }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: gridColor },
                        ticks: { color: labelColor, font: { family: 'Outfit' } }
                    },
                    y: {
                        grid: { color: gridColor },
                        ticks: { color: labelColor, font: { family: 'Outfit' } }
                    }
                }
            }
        });
    }

    function loadChartData() {
        fetch('/api/history')
            .then(res => res.json())
            .then(data => {
                const labels = data.map(item => {
                    // Format YYYY-MM-DD to MM/DD
                    const parts = item.date.split('-');
                    return `${parts[1]}/${parts[2]}`;
                });
                const consumed = data.map(item => item.energy_consumed_kwh);
                const saved = data.map(item => item.energy_saved_kwh);
                
                if (energyChart) {
                    energyChart.destroy();
                }
                initChart(labels, consumed, saved);
            })
            .catch(err => console.error('Error fetching stats:', err));
    }

    loadChartData();
    // Re-render chart on theme changes to keep colors aligned
    document.getElementById('theme-toggle').addEventListener('click', () => {
        setTimeout(loadChartData, 100);
    });


    // 2. DOM Elements & State
    const occupancyVal = document.getElementById('occupancy-val');
    const occupancyTimer = document.getElementById('occupancy-timer');
    const motionIcon = document.getElementById('motion-icon');
    
    const tempVal = document.getElementById('temp-val');
    const humidityVal = document.getElementById('humidity-val');
    
    const bulbIcon = document.getElementById('bulb-state-icon');
    const bulbText = document.getElementById('bulb-status-text');
    const fanIcon = document.getElementById('fan-state-icon');
    const fanText = document.getElementById('fan-status-text');
    const savingReason = document.getElementById('saving-reason');
    
    const energySavedVal = document.getElementById('energy-saved-val');
    const energyPercentage = document.getElementById('energy-percentage');
    
    const serialConsole = document.getElementById('serial-console');
    
    // Simulation controls
    const btnToggleAuto = document.getElementById('btn-toggle-auto');
    const btnTriggerMotion = document.getElementById('btn-trigger-motion');
    const sliderTemp = document.getElementById('slider-temp');
    const valTemp = document.getElementById('val-temp');
    const thresholdText = document.getElementById('threshold-text');
    const sliderTimeout = document.getElementById('slider-timeout');
    const valTimeout = document.getElementById('val-timeout');

    let prevLightStatus = null;
    let prevFanStatus = null;
    let prevMotionStatus = null;

    // Helper to log in console output
    function logToSerial(message, type = 'info') {
        const timeStr = new Date().toLocaleTimeString();
        const line = document.createElement('div');
        line.className = 'console-line';
        if (type === 'action') line.className += ' status-change';
        line.innerText = `[${timeStr}] ${message}`;
        serialConsole.appendChild(line);
        serialConsole.scrollTop = serialConsole.scrollHeight;
        
        // Keep logs under 60 lines
        while (serialConsole.children.length > 60) {
            serialConsole.removeChild(serialConsole.firstChild);
        }
    }

    // 3. Server-Sent Events Telemetry Stream
    const eventSource = new EventSource('/api/stream');
    
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        updateUI(data);
    };

    eventSource.onerror = (err) => {
        console.error('SSE Error, falling back to REST polling', err);
        // Fallback polling loop
        const pollingInterval = setInterval(() => {
            fetch('/api/telemetry')
                .then(res => res.json())
                .then(updateUI)
                .catch(err => console.error(err));
        }, 2000);
        eventSource.close();
    };

    function updateUI(data) {
        if (!data || !data.sensor) return;

        const sensor = data.sensor;
        const stats = data.stats;
        const config = data.simulator_config;

        // Threshold and timeouts configurations
        thresholdText.innerText = config.temp_threshold.toFixed(1);
        sliderTimeout.value = config.motion_timeout;
        valTimeout.innerText = config.motion_timeout + 's';
        
        // Autopilot status
        if (config.auto_mode) {
            btnToggleAuto.innerText = 'Autopilot ON';
            btnToggleAuto.style.background = 'var(--color-on)';
        } else {
            btnToggleAuto.innerText = 'Autopilot OFF';
            btnToggleAuto.style.background = 'var(--text-muted)';
        }

        // Live Environment Metrics
        tempVal.innerText = sensor.temperature.toFixed(1);
        humidityVal.innerText = `(${sensor.humidity.toFixed(0)}% RH)`;
        
        // Update slider value display if not being dragged
        if (document.activeElement !== sliderTemp) {
            sliderTemp.value = sensor.temperature;
            valTemp.innerText = sensor.temperature.toFixed(1) + '°C';
        }

        // Occupancy state
        const isOccupied = sensor.motion_detected === 1;
        if (isOccupied) {
            occupancyVal.innerHTML = '<span class="occupancy-indicator active"><i class="fa-solid fa-user-check"></i> Occupied</span>';
            occupancyTimer.innerHTML = '<i class="fa-solid fa-circle-play" style="color:var(--color-on)"></i> Human presence active';
            motionIcon.style.color = 'var(--color-on)';
            motionIcon.style.transform = 'scale(1.1)';
        } else {
            occupancyVal.innerHTML = '<span class="occupancy-indicator inactive"><i class="fa-solid fa-user-slash"></i> Vacant</span>';
            if (config.time_since_motion < config.motion_timeout) {
                const remaining = Math.max(0, Math.ceil(config.motion_timeout - config.time_since_motion));
                occupancyTimer.innerHTML = `<i class="fa-solid fa-hourglass-half" style="color:var(--color-alert)"></i> Shutdown in ${remaining}s`;
            } else {
                occupancyTimer.innerHTML = '<i class="fa-solid fa-clock"></i> Classroom unoccupied';
            }
            motionIcon.style.color = 'var(--text-muted)';
            motionIcon.style.transform = 'scale(1)';
        }

        // Appliance States (Light & Fan)
        const lightOn = sensor.light_status === 1;
        const fanOn = sensor.fan_status === 1;

        // Light styling
        if (lightOn) {
            bulbIcon.style.color = '#eab308'; // Glowing yellow
            bulbIcon.style.filter = 'drop-shadow(0 0 8px rgba(234, 179, 8, 0.6))';
            bulbText.className = 'device-status-pill on';
            bulbText.innerText = 'Light ON';
        } else {
            bulbIcon.style.color = 'var(--text-muted)';
            bulbIcon.style.filter = 'none';
            bulbText.className = 'device-status-pill off';
            bulbText.innerText = 'Light OFF';
        }

        // Fan styling
        if (fanOn) {
            fanIcon.style.color = 'var(--secondary)'; // Cool blue fan
            fanIcon.style.animation = 'spin 1.5s linear infinite';
            fanText.className = 'device-status-pill on';
            fanText.innerText = 'Fan ON';
        } else {
            fanIcon.style.color = 'var(--text-muted)';
            fanIcon.style.animation = 'none';
            fanText.className = 'device-status-pill off';
            fanText.innerText = 'Fan OFF';
        }

        // Saving Reason
        if (!isOccupied && config.time_since_motion >= config.motion_timeout) {
            savingReason.innerHTML = '<span style="color: var(--color-on); font-weight: 500;"><i class="fa-solid fa-shield-halved"></i> Powering off (Room empty)</span>';
        } else if (isOccupied && !fanOn && sensor.temperature < config.temp_threshold) {
            savingReason.innerHTML = '<span style="color: var(--color-on); font-weight: 500;"><i class="fa-solid fa-snowflake"></i> Fan off (Temp < ' + config.temp_threshold + '°C)</span>';
        } else {
            savingReason.innerHTML = '<i class="fa-solid fa-check"></i> Running optimal parameters';
        }

        // Energy Savings Today
        energySavedVal.innerText = stats.energy_saved_kwh.toFixed(3) + ' kWh';
        
        // Calculate saving percentage compared to always-on baseline
        const totalBaseline = stats.energy_consumed_kwh + stats.energy_saved_kwh;
        const savePct = totalBaseline > 0 ? (stats.energy_saved_kwh / totalBaseline) * 100 : 0;
        energyPercentage.innerHTML = `<i class="fa-solid fa-arrow-trend-up"></i> Saving ${savePct.toFixed(1)}% of power`;

        // 4. Scrolling Serial Console updates
        let logPacket = `[ESP8266] RX -> PIR:${sensor.motion_detected} | T:${sensor.temperature.toFixed(1)}°C | H:${sensor.humidity.toFixed(0)}% | LIGHT:${sensor.light_status} | FAN:${sensor.fan_status}`;
        logToSerial(logPacket, 'info');

        // Capture actions/transitions to highlight in console
        if (prevMotionStatus !== null && prevMotionStatus !== sensor.motion_detected) {
            if (isOccupied) {
                logToSerial('ESP8266: [PIR EVENT] Human Presence Detected!', 'action');
            } else {
                logToSerial('ESP8266: [PIR EVENT] Area Vacated.', 'action');
            }
        }
        if (prevLightStatus !== null && prevLightStatus !== sensor.light_status) {
            logToSerial(`RELAY MODULE: Light switched ${lightOn ? 'ON' : 'OFF'}`, 'action');
        }
        if (prevFanStatus !== null && prevFanStatus !== sensor.fan_status) {
            logToSerial(`RELAY MODULE: Fan switched ${fanOn ? 'ON' : 'OFF'}`, 'action');
        }

        prevLightStatus = sensor.light_status;
        prevFanStatus = sensor.fan_status;
        prevMotionStatus = sensor.motion_detected;
    }


    // 4. REST API Handlers for Simulator Controls
    function postSimulationSettings(payload) {
        fetch('/api/simulate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        })
        .then(res => res.json())
        .then(res => {
            if (res.status === 'success') {
                if (payload.action === 'trigger_motion') {
                    logToSerial('SIMULATOR -> Command Sent: Trigger PIR Motion Detection', 'action');
                } else if (payload.action === 'set_temp') {
                    logToSerial(`SIMULATOR -> Command Sent: Set Temp to ${payload.temperature}°C`, 'info');
                } else if (payload.action === 'set_timeout') {
                    logToSerial(`SIMULATOR -> Command Sent: Set Timeout to ${payload.timeout}s`, 'info');
                } else if (payload.action === 'toggle_auto') {
                    logToSerial(`SIMULATOR -> Autopilot toggled to: ${res.auto_mode}`, 'action');
                }
            }
        })
        .catch(err => console.error(err));
    }

    // Connect slider listeners
    sliderTemp.addEventListener('input', (e) => {
        const val = parseFloat(e.target.value);
        valTemp.innerText = val.toFixed(1) + '°C';
    });
    
    sliderTemp.addEventListener('change', (e) => {
        const val = parseFloat(e.target.value);
        postSimulationSettings({ action: 'set_temp', temperature: val });
    });

    sliderTimeout.addEventListener('input', (e) => {
        const val = parseInt(e.target.value);
        valTimeout.innerText = val + 's';
    });
    
    sliderTimeout.addEventListener('change', (e) => {
        const val = parseInt(e.target.value);
        postSimulationSettings({ action: 'set_timeout', timeout: val });
    });

    // Button click listeners
    btnTriggerMotion.addEventListener('click', () => {
        postSimulationSettings({ action: 'trigger_motion', duration: 15 });
    });

    btnToggleAuto.addEventListener('click', () => {
        postSimulationSettings({ action: 'toggle_auto' });
    });
});

// CSS Keyframe Spinning animation for fan
const styleSheet = document.createElement('style');
styleSheet.innerText = `
@keyframes spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}
`;
document.head.appendChild(styleSheet);
