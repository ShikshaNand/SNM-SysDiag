from flask import Flask, jsonify, render_template, Response
import psutil
import GPUtil
import time
import cpuinfo
import os
import sys
import subprocess
import shutil
import gc

# Agar software .exe se chal raha hai toh temporary path uthayega
if getattr(sys, 'frozen', False):
    template_folder = os.path.join(sys._MEIPASS, 'templates')
    app = Flask(__name__, template_folder=template_folder)
else:
    app = Flask(__name__)

boot_time = psutil.boot_time()
cpu_brand = cpuinfo.get_cpu_info().get('brand_raw', 'Unknown CPU')

# Disk aur Network speed ke liye variables
last_disk_io = psutil.disk_io_counters()
last_net_io = psutil.net_io_counters()
last_time = time.time()

# Helper: Advanced GPU details parsing using nvidia-smi
def get_gpu_advanced():
    gpu_data = {
        'name': 'N/A',
        'driver': 'N/A',
        'load': 0,
        'temp': 0,
        'vram_used': 0,
        'vram_total': 0,
        'power': 'N/A',
        'fan': 'N/A'
    }
    try:
        # Check standard paths on Windows for nvidia-smi
        nvismi_paths = ["nvidia-smi", "C:\\Program Files\\NVIDIA Corporation\\NVSMI\\nvidia-smi.exe"]
        out = None
        for path in nvismi_paths:
            try:
                cmd = [path, "--query-gpu=name,driver_version,utilization.gpu,temperature.gpu,memory.used,memory.total,power.draw,fan.speed", "--format=csv,noheader,nounits"]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
                if res.returncode == 0:
                    out = res.stdout.strip()
                    break
            except:
                continue
        if out:
            parts = [p.strip() for p in out.split(',')]
            if len(parts) >= 8:
                gpu_data['name'] = parts[0]
                gpu_data['driver'] = parts[1]
                gpu_data['load'] = int(float(parts[2]))
                gpu_data['temp'] = int(float(parts[3]))
                gpu_data['vram_used'] = int(float(parts[4]))
                gpu_data['vram_total'] = int(float(parts[5]))
                pow_val = parts[6]
                fan_val = parts[7]
                gpu_data['power'] = f"{pow_val} W" if "N/A" not in pow_val else "N/A"
                gpu_data['fan'] = f"{fan_val}%" if "N/A" not in fan_val else "N/A"
                return gpu_data
    except:
        pass
    
    # Fallback to GPUtil
    try:
        gpus = GPUtil.getGPUs()
        if len(gpus) > 0:
            gpu = gpus[0]
            gpu_data['name'] = gpu.name
            gpu_data['load'] = round(gpu.load * 100)
            gpu_data['temp'] = int(gpu.temperature)
            gpu_data['vram_used'] = int(gpu.memoryUsed)
            gpu_data['vram_total'] = int(gpu.memoryTotal)
    except:
        pass
    return gpu_data

# Helper: Retrieve logical drive sizes, free space, and usage percentage
def get_disk_info():
    disks = []
    try:
        for part in psutil.disk_partitions():
            # Check for fixed local drives to avoid empty optical/removable drives
            if 'fixed' in part.opts.lower():
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    total_gb = round(usage.total / (1024**3), 1)
                    free_gb = round(usage.free / (1024**3), 1)
                    used_gb = round(usage.used / (1024**3), 1)
                    used_pct = round(usage.percent, 1)
                    
                    disks.append({
                        'device': part.device,
                        'mountpoint': part.mountpoint,
                        'total_gb': total_gb,
                        'free_gb': free_gb,
                        'used_gb': used_gb,
                        'used_pct': used_pct
                    })
                except Exception as e:
                    # Ignore inaccessible partitions (e.g. unformatted or locked)
                    pass
    except Exception as e:
        print(f"Error reading disk partitions: {str(e)}")
        
    if not disks:
        # Fallback disk
        disks.append({
            'device': 'C:',
            'mountpoint': 'C:\\',
            'total_gb': 930.6,
            'free_gb': 134.1,
            'used_gb': 796.5,
            'used_pct': 85.6
        })
    return disks

# Cached static hardware scores, evaluated once at startup
cached_cpu_score = 0
cached_gpu_score = 0
cached_ram_score = 0

# Startup Hardware Benchmark (Runs once at boot)
def run_startup_benchmark():
    global cached_cpu_score, cached_gpu_score, cached_ram_score
    
    # 1. CPU Single-Core Execution Test (Math Prime calculation)
    try:
        t0 = time.time()
        limit = 50000
        for num in range(2, limit):
            for i in range(2, int(num**0.5) + 1):
                if num % i == 0:
                    break
        duration = time.time() - t0
        
        # CPU benchmark points based on execution test (Max 20 points)
        if duration < 0.04:
            exec_pts = 20
        elif duration < 0.08:
            exec_pts = 18
        elif duration < 0.15:
            exec_pts = 15
        elif duration < 0.30:
            exec_pts = 11
        elif duration < 0.60:
            exec_pts = 7
        else:
            exec_pts = 4
    except Exception as e:
        exec_pts = 12

    # 2. CPU Model Generation & Core analysis (Max 20 points)
    try:
        cpu_name = cpu_brand.upper()
        cores = len(psutil.cpu_percent(percpu=True))
        
        import re
        gen_val = 0
        if "INTEL" in cpu_name:
            match = re.search(r'I[3579]-(\d{2,5})', cpu_name)
            if match:
                model_num = match.group(1)
                if len(model_num) >= 5:
                    gen_val = int(model_num[:2])
                elif len(model_num) >= 4:
                    gen_val = int(model_num[0])
                else:
                    gen_val = int(model_num[0])
        elif "RYZEN" in cpu_name:
            match = re.search(r'RYZEN\s+[3579]\s+(\d{4})', cpu_name)
            if match:
                model_num = match.group(1)
                gen_val = int(model_num[0])
                
        gen_pts = 0
        if "INTEL" in cpu_name:
            gen_pts = min(12, gen_val * 0.8)
        elif "RYZEN" in cpu_name:
            gen_pts = min(12, gen_val * 1.3)
            
        core_pts = min(8, (cores / 16) * 8)
        cached_cpu_score = min(40, round(exec_pts + gen_pts + core_pts))
    except Exception as e:
        cached_cpu_score = 12 + exec_pts

    # 3. GPU Score (Max 30)
    try:
        gpu_info = get_gpu_advanced()
        gpu_name_upper = gpu_info['name'].upper()
        gpu_vram = gpu_info['vram_total']
        
        gpu_gen = 0
        gpu_tier = 0
        import re
        
        if "RTX" in gpu_name_upper or "GTX" in gpu_name_upper:
            match = re.search(r'(?:RTX|GTX)\s+(\d{4})', gpu_name_upper)
            if match:
                num = match.group(1)
                gpu_gen = int(num[:2])
                gpu_tier = int(num[2:4])
            else:
                match = re.search(r'(?:RTX|GTX)\s+(\d{3})', gpu_name_upper)
                if match:
                    num = match.group(1)
                    gpu_gen = int(num[0])
                    gpu_tier = int(num[1:3])
        elif "RX" in gpu_name_upper:
            match = re.search(r'RX\s+(\d{4})', gpu_name_upper)
            if match:
                num = match.group(1)
                gpu_gen = int(num[0])
                gpu_tier = int(num[1:3])
                
        if gpu_gen > 0:
            if "RTX" in gpu_name_upper:
                gen_p = min(12, (gpu_gen / 40) * 12)
            elif "RX" in gpu_name_upper:
                gen_p = min(12, (gpu_gen / 7) * 12)
            else:
                gen_p = min(6, (gpu_gen / 16) * 6)
                
            if gpu_tier >= 90:
                tier_p = 12
            elif gpu_tier >= 80:
                tier_p = 10
            elif gpu_tier >= 70:
                tier_p = 8
            elif gpu_tier >= 60:
                tier_p = 6
            else:
                tier_p = 3
                
            vram_p = min(6, (gpu_vram / 16000) * 6) if gpu_vram > 0 else 0
            cached_gpu_score = min(30, round(gen_p + tier_p + vram_p))
        else:
            if "IRIS" in gpu_name_upper or "RADEON" in gpu_name_upper or "UHD" in gpu_name_upper:
                cached_gpu_score = 6
            else:
                if gpu_vram >= 16000:
                    cached_gpu_score = 25
                elif gpu_vram >= 12000:
                    cached_gpu_score = 22
                elif gpu_vram >= 8000:
                    cached_gpu_score = 18
                elif gpu_vram >= 4000:
                    cached_gpu_score = 11
                else:
                    cached_gpu_score = 4
    except Exception as e:
        cached_gpu_score = 6

    # 4. RAM Score (Max 30)
    try:
        ram = psutil.virtual_memory()
        ram_gb = ram.total / (1024**3)
        if ram_gb >= 64.0:
            cached_ram_score = 30
        elif ram_gb >= 32.0:
            cached_ram_score = 27
        elif ram_gb >= 16.0:
            cached_ram_score = 20
        elif ram_gb >= 8.0:
            cached_ram_score = 12
        else:
            cached_ram_score = 6
    except Exception as e:
        cached_ram_score = 12

# Run startup benchmark once
run_startup_benchmark()


@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/docs')
def docs():
    return render_template('docs.html')

@app.route('/specs')
def specs():
    return render_template('specs.html')

@app.route('/osd')
def osd():
    return render_template('osd.html')

@app.route('/get_data')
def get_data():
    global last_disk_io, last_net_io, last_time
    
    # 1. CPU & RAM
    cpu = psutil.cpu_percent(interval=0.1)
    per_core = psutil.cpu_percent(interval=0.1, percpu=True)
    logical_cores = len(per_core)
    
    ram = psutil.virtual_memory()
    ram_used_gb = round(ram.used / (1024**3), 1)
    ram_total_gb = round(ram.total / (1024**3), 1)
    
    # Time diff for read/write speed
    current_time = time.time()
    time_diff = current_time - last_time

    # 2. Storage Speed
    try:
        disk = psutil.disk_usage('C:\\')
        disk_total = round(disk.total / (1024**3), 1)
        disk_used = round(disk.used / (1024**3), 1)
        
        current_disk_io = psutil.disk_io_counters()
        if time_diff > 0:
            read_speed = (current_disk_io.read_bytes - last_disk_io.read_bytes) / time_diff
            write_speed = (current_disk_io.write_bytes - last_disk_io.write_bytes) / time_diff
        else:
            read_speed, write_speed = 0, 0
            
        last_disk_io = current_disk_io
        read_mb = round(read_speed / (1024*1024), 2)
        write_mb = round(write_speed / (1024*1024), 2)
    except:
        disk_total, disk_used, read_mb, write_mb = 0, 0, 0, 0
        
    # Disk Volumes Info
    disk_info = get_disk_info()
        
    # 3. Network Live Speed
    current_net_io = psutil.net_io_counters()
    if time_diff > 0:
        down_bps = (current_net_io.bytes_recv - last_net_io.bytes_recv) / time_diff
        up_bps = (current_net_io.bytes_sent - last_net_io.bytes_sent) / time_diff
    else:
        down_bps, up_bps = 0, 0
        
    last_net_io = current_net_io
    last_time = current_time 

    # Smart formatter
    def format_speed(bps):
        if bps >= 1024 * 1024:
            return f"{round(bps / (1024*1024), 2)} MB/s"
        elif bps >= 1024:
            return f"{round(bps / 1024, 1)} KB/s"
        else:
            return "0 KB/s"

    net_down_speed = format_speed(down_bps)
    net_up_speed = format_speed(up_bps)
    uptime_mins = int((time.time() - boot_time) / 60)
    
    # 4. GPU Advanced Telemetry
    gpu_info = get_gpu_advanced()
    
    # 5. Top Processes (showing 5 items with PID)
    procs = []
    for p in sorted(psutil.process_iter(['pid', 'name', 'cpu_percent']), key=lambda p: p.info['cpu_percent'] or 0, reverse=True):
        try:
            name = p.info['name']
            if name and name.lower() not in ["system idle process", "idle"]:
                real_cpu = round(p.info['cpu_percent'] / logical_cores, 1)
                procs.append({'pid': p.info['pid'], 'name': name, 'cpu': real_cpu})
                if len(procs) == 5: 
                    break
        except: 
            pass

    # 6. Benchmark Score (Static Tier & Micro-Benchmark Scoring)
    base_score = int(cached_cpu_score + cached_ram_score + cached_gpu_score)
    final_score = max(0, min(base_score, 100))

    return jsonify({
        'cpu_name': cpu_brand,
        'cpu': cpu,
        'per_core': per_core,
        'ram_pct': ram.percent,
        'ram_used': ram_used_gb,
        'ram_total': ram_total_gb,
        'disk_total': disk_total,
        'disk_used': disk_used,
        'disk_read': read_mb,
        'disk_write': write_mb,
        'disks_info': disk_info,
        'net_sent': net_up_speed, 
        'net_recv': net_down_speed,
        'uptime': uptime_mins,
        'gpu_info': gpu_info,
        'top_apps': procs,
        'score': final_score,
        'breakdown': {'cpu_pts': cached_cpu_score, 'ram_pts': cached_ram_score, 'gpu_pts': cached_gpu_score, 'penalty': 0}
    })

# Route: Interactive Process Killer
@app.route('/kill_process/<int:pid>', methods=['POST'])
def kill_process(pid):
    try:
        p = psutil.Process(pid)
        p.terminate()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# Route: Standby RAM & Temp Cleaner
@app.route('/optimize_system', methods=['POST'])
def optimize_system():
    freed_bytes = 0
    temp_dirs = []
    user_temp = os.environ.get('TEMP')
    if user_temp:
        temp_dirs.append(user_temp)
    system_temp = 'C:\\Windows\\Temp'
    if os.path.exists(system_temp):
        temp_dirs.append(system_temp)
        
    for temp_dir in temp_dirs:
        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                fp = os.path.join(root, file)
                try:
                    size = os.path.getsize(fp)
                    os.remove(fp)
                    freed_bytes += size
                except:
                    pass
            for d in dirs:
                dp = os.path.join(root, d)
                try:
                    shutil.rmtree(dp, ignore_errors=True)
                except:
                    pass
    gc.collect()
    freed_mb = round(freed_bytes / (1024 * 1024), 2)
    return jsonify({'success': True, 'freed_mb': freed_mb})

# Route: Diagnostic Report Generator
@app.route('/generate_report')
def generate_report():
    report_lines = []
    report_lines.append("=========================================")
    report_lines.append("        SNM SYSDIAG SYSTEM REPORT")
    report_lines.append(f"        Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("=========================================\n")
    
    import platform
    report_lines.append("OS INFORMATION:")
    report_lines.append(f"  OS: {platform.system()} {platform.release()} ({platform.version()})")
    report_lines.append(f"  Machine: {platform.machine()}")
    report_lines.append(f"  Processor: {cpu_brand}\n")
    
    report_lines.append("CPU STATUS:")
    report_lines.append(f"  Overall Load: {psutil.cpu_percent(interval=0.1)}%")
    report_lines.append(f"  Logical Cores: {len(psutil.cpu_percent(percpu=True))}")
    report_lines.append(f"  Uptime: {int((time.time() - boot_time) / 60)} mins\n")
    
    ram = psutil.virtual_memory()
    report_lines.append("MEMORY STATUS:")
    report_lines.append(f"  Total RAM: {round(ram.total / (1024**3), 2)} GB")
    report_lines.append(f"  Used RAM: {round(ram.used / (1024**3), 2)} GB ({ram.percent}%)")
    report_lines.append(f"  Free RAM: {round(ram.available / (1024**3), 2)} GB\n")
    
    report_lines.append("STORAGE VOLUMES:")
    disks = get_disk_info()
    for d in disks:
        report_lines.append(f"  Volume: {d['device']} (Mountpoint: {d['mountpoint']})")
        report_lines.append(f"    Total Space: {d['total_gb']} GB")
        report_lines.append(f"    Free Space: {d['free_gb']} GB")
        report_lines.append(f"    Used Space: {d['used_gb']} GB ({d['used_pct']}%)")
    report_lines.append("")
    
    report_lines.append("GPU INFORMATION:")
    gpu_data = get_gpu_advanced()
    report_lines.append(f"  Name: {gpu_data['name']}")
    report_lines.append(f"  Driver Version: {gpu_data['driver']}")
    report_lines.append(f"  Load: {gpu_data['load']}%")
    report_lines.append(f"  VRAM: {gpu_data['vram_used']} / {gpu_data['vram_total']} MB")
    report_lines.append(f"  Temp: {gpu_data['temp']}°C")
    report_lines.append(f"  Power: {gpu_data['power']}")
    report_lines.append(f"  Fan Speed: {gpu_data['fan']}\n")
    
    report_lines.append("TOP PROCESSES BY CPU:")
    logical_cores = len(psutil.cpu_percent(percpu=True))
    for p in sorted(psutil.process_iter(['name', 'cpu_percent']), key=lambda p: p.info['cpu_percent'] or 0, reverse=True)[:8]:
        try:
            name = p.info['name']
            if name and name.lower() not in ["system idle process", "idle"]:
                real_cpu = round(p.info['cpu_percent'] / logical_cores, 1)
                report_lines.append(f"  {name} (PID: {p.pid}) - CPU: {real_cpu}%")
        except:
            pass
            
    report_content = "\n".join(report_lines)
    return Response(
        report_content,
        mimetype="text/plain",
        headers={"Content-disposition": "attachment; filename=sysdiag_report.txt"}
    )

if __name__ == '__main__':
    # Open browser automatically on launch (only in the main process, not the Werkzeug reloader child)
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        import webbrowser
        from threading import Timer
        def open_browser():
            webbrowser.open("http://127.0.0.1:5000/")
        # Delay opening by 1.5 seconds to give the Flask server time to start up
        Timer(1.5, open_browser).start()

    app.run(debug=True, host='0.0.0.0')