import json
import os
import time
from matplotlib.animation import FuncAnimation
import matplotlib.pyplot as plt
import tkinter as tk

os.system("cls")

def get_packets(PATH=r"C:\Users\varun\Desktop\flight_software\telemetry_store.jsonl"):
    with open(PATH, "r") as f:
        for line in f:
            yield json.loads(line)

def standard_log_run():
    for packet in get_packets():
        print(packet)
        time.sleep(standard_log_speed())

def time_defined_log_run(timestop, timestart=0):
    if timestop < timestart:
        raise Exception("stop time cannot be lesser than start time")
    for packet in get_packets():
        if timestart <= packet["time"] <= timestop:
            yield packet
            #time.sleep(standard_log_speed())
    
def time_defined_log_run_sims(timestop, timestart=0):
    if timestop < timestart:
        raise Exception("stop time cannot be lesser than start time")
    for packet in get_packets(r"C:\Users\varun\Desktop\flight_software\telemetry_store_simulated.jsonl"):
        if timestart <= packet["time"] <= timestop:
            yield packet
            
def packet_at_time(time):
    for packet in get_packets():
        if packet["time"]==time:
            print(packet)
            #time.sleep(standard_log_speed())

def standard_log_speed(speed=0.5):
    return 1/speed

def print_stats():
    stats_dict = {}
    with open(r"C:\Users\Varunbhat\Desktop\flight_software\telemetry_stats.jsonl","r") as g:
        stats_dict = json.loads(g.readline())
    return stats_dict

def detect_flight_phases(packets):
    phases = {}
    boost_start = packets[0]["time"]
    for i in range(1, len(packets)):
        current = packets[i]
        previous = packets[i - 1]
        
        if previous["acceleration"] > 0 and current["acceleration"] < 0:
            phases["BOOST_END"] = current["time"]
        
        if previous["velocity"] > 0 and current["velocity"] <= 0:
            phases["APOGEE"] = current["time"]

        if current["altitude"] <= 0:
            phases["LANDING"] = current["time"]
            break

    phases["BOOST_START"] = boost_start

    return phases

def graph_drawing(generator,comparison=False):
    # initial data
    timeaxis = [0]
    distance = [0]
    velocity = [0]

    # creating the first plot and frame
    fig, ax = plt.subplots(1,3,sharex=True)
    ax[0].set_title("Altitude vs Time")
    ax[1].yaxis.set_label_position("right")
    ax[1].set_title("Velocity vs Time")
    ax[0].set_ylabel("Altitude (m)")
    ax[1].set_ylabel("Velocity (m/s)")
    ax[2].axis("off")
    fig.supxlabel("Time (s)")

    hud = ax[2].text(0.02,0.98,"",transform=ax[2].transAxes,verticalalignment="top",bbox=dict(facecolor="white", alpha=0.8))
    summary_box = ax[2].text(0.02,0.60,"",transform=ax[2].transAxes,verticalalignment="top",bbox=dict(facecolor="white", alpha=0.8))
    graph_alti = ax[0].plot(timeaxis,distance,color = 'g')[0]
    graph_vel = ax[1].plot(timeaxis,velocity,color = 'r')[0]
    ax[1].axhline(0,color='black',linestyle='--',linewidth=1)
    graph_alti.set_picker(5)
    graph_vel.set_picker(5)

    cursor_alt = ax[0].axvline(
        x=0,
        color="black",
        linestyle=":",
        linewidth=1
    )

    cursor_vel = ax[1].axvline(
        x=0,
        color="black",
        linestyle=":",
        linewidth=1
    )
    gen = iter(generator)

    # updates the data and graph
    def update(frame):
        # updating the data
        try:
            packet = next(gen)
            timeaxis.append(packet["time"])
            distance.append(packet["altitude"])
            velocity.append(packet["velocity"])

            # creating a new graph or updating the graph
            graph_alti.set_xdata(timeaxis)
            graph_alti.set_ydata(distance)
            graph_vel.set_xdata(timeaxis)
            graph_vel.set_ydata(velocity)
            ax[0].set_xlim(timeaxis[0], max(timeaxis)+1)
            ax[0].set_ylim(distance[0],max(distance)+100)
            ax[1].set_xlim(timeaxis[0], max(timeaxis)+1)
            ax[1].set_ylim(min(velocity),max(velocity)+10)
            
            current_time = packet["time"]
            if current_time < phases["BOOST_END"]:
                phase = "BOOST"
            elif current_time < phases["APOGEE"]:
                phase = "COAST"
            elif current_time < phases["LANDING"]:
                phase = "DESCENT"
            else:
                phase = "LANDED"
            hud.set_text(
                "MISSION STATUS\n\n"
                f"Phase: {phase}\n\n"
                f"Packet ID: {packet['packet']}\n"
                f"Time: {packet['time']} s\n"
                f"Altitude: {packet['altitude']} m\n"
                f"Velocity: {packet['velocity']} m/s"
            )
        except StopIteration:
            print("telemetry stream ended")
            if not comparison:
                summary_box.set_text(
                    "MISSION SUMMARY\n\n"
                    + mission_summary(packets_prac, phases)
                    + "\n\nTelemetry stream ended."
                )
            else:
                    summary_box.set_text(
                    analysis_engine(packets_prac,simulated_packets)[0]
                    + "\n\nTelemetry stream ended."
                )
            anim.event_source.stop()
    anim = FuncAnimation(fig, update, frames = None,interval=500)  
    phases = detect_flight_phases(packets_prac)
    for axisselect in ax[:2]:
        axisselect.axvspan(
            phases["BOOST_START"],
            phases["BOOST_END"],
            color='orange',
            alpha=0.3,
            label="BOOST"
        )
        axisselect.axvspan(
            phases["BOOST_END"],
            phases["APOGEE"],
            color='blue',
            alpha=0.3,
            label="COAST"
        )
        axisselect.axvspan(
            phases["APOGEE"],
            phases["LANDING"],
            color='red',
            alpha=0.3,
            label="DESCENT"
        )
        axisselect.axvline(
            phases["APOGEE"],
            color="gold",
            linestyle="--",
            linewidth=2,
            label="APOGEE"
        )
        axisselect.legend()
    return fig,ax,anim,graph_alti,graph_vel,cursor_alt,cursor_vel,hud,summary_box

def simulated_graphing(fig,ax,anim,simulated_packets):
    timeaxis = [0]
    distance = [0]
    velocity = [0]

    graph_alti_sims = ax[0].plot(timeaxis,distance,color = 'gray',label="Simulated Altitude")[0]
    graph_vel_sims = ax[1].plot(timeaxis,velocity,color = 'gray',label="Simulated Velocity")[0]
    ax[0].legend()
    ax[1].legend()
    gen = iter(simulated_packets)
    
    def update(frame):
        try:
            packet = next(gen)
            timeaxis.append(packet["time"])
            distance.append(packet["altitude"])
            velocity.append(packet["velocity"])

            graph_alti_sims.set_xdata(timeaxis)
            graph_alti_sims.set_ydata(distance)
            graph_vel_sims.set_xdata(timeaxis)
            graph_vel_sims.set_ydata(velocity)
            ax[0].set_xlim(timeaxis[0], max(timeaxis)+1)
            ax[0].set_ylim(distance[0],max(distance)+100)
            ax[1].set_xlim(timeaxis[0], max(timeaxis)+1)
            ax[1].set_ylim(min(velocity),max(velocity)+10)
        except StopIteration:
            print("simulated telemetry stream ended")
            fige,axe,graphae,graphve = error_graphing(*analysis_engine(packets_prac,simulated_packets)[1:])
            fige.show()
            anim.event_source.stop()
    anim = FuncAnimation(fig, update, frames = None,interval=500)
    return anim,graph_alti_sims,graph_vel_sims

packets_prac = list(time_defined_log_run(40))
simulated_packets = list(time_defined_log_run_sims(40))

def enable_interaction(fig,ax,packets,grapha,graphv):
    ann = ax[0].annotate("",xy=(0,0),arrowprops=dict(facecolor='black', shrink=0.05))
    ann.set_visible(False)
    def pick_event(event):
        nonlocal ann
        timex = event.xdata
        try:
            closest_time_packet = min(packets,key=lambda p:abs(p["time"]-timex))
        except TypeError:
            return
        if event.inaxes and grapha.contains(event)[0]:
            ann.remove()
            ann = ax[0].annotate(("\n".join(f"{keys}={values}" for keys,values in closest_time_packet.items())),xy=(timex,event.ydata),arrowprops=dict(facecolor='black', shrink=0.05))
            ann.set_visible(True)

        if event.inaxes and graphv.contains(event)[0]:
            ann.remove()
            ann = ax[1].annotate(("\n".join(f"{keys}={values}" for keys,values in closest_time_packet.items())),xy=(timex,event.ydata),arrowprops=dict(facecolor='black', shrink=0.05))
            ann.set_visible(True)
            
        if event.inaxes in [ax[0],ax[1]]:
            cursor_alt.set_xdata([timex])
            cursor_vel.set_xdata([timex])
            fig.canvas.draw_idle()
            hud.set_text(
                "FLIGHT INSPECTION\n\n"
                f"Packet ID: {closest_time_packet['packet']}\n"
                f"Time: {closest_time_packet['time']} s\n"
                f"Altitude: {closest_time_packet['altitude']} m\n"
                f"Velocity: {closest_time_packet['velocity']} m/s"
            )
        if not grapha.contains(event)[0] and not graphv.contains(event)[0]:
            ann.set_visible(False)
            fig.canvas.draw_idle()
    fig.canvas.mpl_connect("motion_notify_event",pick_event)

def analysis_engine(practical_packets,simulated_packets):
    error_alti = [
    (
        abs(p["altitude"] - s["altitude"])
        / abs(s["altitude"])
        * 100
    )
    if s["altitude"] != 0
    else 0
    for p,s in zip(practical_packets, simulated_packets)
]
    error_vel = [
    (
        abs(p["velocity"] - s["velocity"])
        / abs(s["velocity"])
        * 100
    )
    if s["velocity"] != 0 and p["velocity"] != 0
    else 0
    for p,s in zip(practical_packets, simulated_packets)
]
    #for mission analysis stuff required
    max_practical_altitude = max(p["altitude"] for p in practical_packets)
    max_simulated_altitude = max(s["altitude"] for s in simulated_packets)
    return(
        "MISSION ANALYSIS\n\n"
        f"Max altitude: {max(error_alti):.1f} m\n"
        f"Expectecd: {max_practical_altitude:.2f}\n"
        f"Simulated: {max_simulated_altitude:.2f}\n"
        f"Error: {max_practical_altitude - max_simulated_altitude:.2f} m\n\n"
        "Max velcoity: \n"
        f"Expected: {max(p['velocity'] for p in practical_packets):.2f} m/s\n"
        f"Simulated: {max(s['velocity'] for s in simulated_packets):.2f} m/s\n"
        f"Error: {max(p['velocity'] for p in practical_packets) - max(s['velocity'] for s in simulated_packets):.2f} m/s\n\n"
        "Apogee time:\n"
        f"Expected: {detect_flight_phases(practical_packets)['APOGEE']:.2f} s\n"
        f"Simulated: {detect_flight_phases(simulated_packets)['APOGEE']:.2f} s\n"
        f"Error: {detect_flight_phases(practical_packets)['APOGEE'] - detect_flight_phases(simulated_packets)['APOGEE']:.2f} s\n\n"
        "Flight duration:\n"
        f"Expected: {practical_packets[-1]['time']:.2f} s\n"
        f"Simulated: {simulated_packets[-1]['time']:.2f} s\n"
        f"Error: {practical_packets[-1]['time'] - simulated_packets[-1]['time']:.2f} s",
        error_alti,error_vel    
    )

def error_graphing(error_alti,error_vel):
    #print("diagnostic print line")
    fig_e,ax_e = plt.subplots(1,2)
    ax_e[0].set_title("Altitude Error vs Time")
    ax_e[1].set_title("Velocity Error vs Time")
    ax_e[0].set_ylabel("Altitude Error (m)")
    ax_e[1].set_ylabel("Velocity Error (m/s)")
    fig_e.supxlabel("Time (s)")
    timeaxis = [p["time"] for p in packets_prac]    
    graph_alti_error = ax_e[0].plot(timeaxis,error_alti,color='purple')[0]
    graph_vel_error = ax_e[1].plot(timeaxis,error_vel,color='brown')[0]
    fig_e.show()
    return fig_e,ax_e,graph_alti_error,graph_vel_error

def mission_summary(packets, phases):
    max_altitude = max(p["altitude"] for p in packets)
    max_velocity = max(p["velocity"] for p in packets)
    flight_duration = packets[-1]["time"]
    boost_duration = phases["BOOST_END"] - phases["BOOST_START"]
    coast_duration = phases["APOGEE"] - phases["BOOST_END"]
    descent_duration = phases["LANDING"] - phases["APOGEE"]
    return (
        f"Flight Duration : {flight_duration:.1f} s\n"
        f"Max Altitude : {max_altitude:.1f} m\n"
        f"Max Velocity : {max_velocity:.1f} m/s\n"
        f"Apogee Time : {phases['APOGEE']:.1f} s\n\n"
        "PHASE BREAKDOWN\n\n"
        f"Boost Duration : {boost_duration:.1f} s\n"
        f"Coast Duration : {coast_duration:.1f} s\n"
        f"Descent Duration : {descent_duration:.1f} s\n\n"
        "EVENT LOG\n\n"
        f"T+{phases['BOOST_START']:.1f} Launch\n"
        f"T+{phases['BOOST_END']:.1f} Burnout\n"
        f"T+{phases['APOGEE']:.1f} Apogee\n"
        f"T+{phases['LANDING']:.1f} Landing"
    )

def run_normal_mode():
    global cursor_alt,cursor_vel,hud,summary_box
    fig,ax,anim,grapha,graphv,cursor_alt,cursor_vel,hud,summary_box = graph_drawing(
        packets_prac
    )

    enable_interaction(
        fig,
        ax,
        packets_prac,
        grapha,
        graphv
    )

    plt.show()

def run_comparison_mode():
    global cursor_alt,cursor_vel,hud,summary_box
    fig,ax,anim,grapha,graphv,cursor_alt,cursor_vel,hud,summary_box = graph_drawing(packets_prac,comparison=True)
    sim_graphing,graph_alti_sims,graph_vel_sims = simulated_graphing(fig,ax,anim,simulated_packets)
    enable_interaction(fig,ax,simulated_packets,graph_alti_sims,graph_vel_sims)
    plt.show()

def launch():
    selected_mode = mode_var.get()

    root.destroy()

    if selected_mode == "normal":
        run_normal_mode()

    else:
        run_comparison_mode()


root = tk.Tk()

root.title("Flight Telemetry System")

root.geometry("350x220")

root.resizable(False,False)

title = tk.Label(
    root,
    text="Flight Telemetry System",
    font=("Arial",14,"bold")
)

title.pack(pady=15)

mode_var = tk.StringVar(value="normal")

tk.Label(
    root,
    text="Select Mode:"
).pack()

tk.Radiobutton(
    root,
    text="Normal Telemetry",
    variable=mode_var,
    value="normal"
).pack()

tk.Radiobutton(
    root,
    text="Comparison Analysis",
    variable=mode_var,
    value="comparison"
).pack()

tk.Button(
    root,
    text="Launch",
    command=launch,
    width=15
).pack(pady=20)

root.mainloop()