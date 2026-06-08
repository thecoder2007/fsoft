import json
import os
import time
from matplotlib.animation import FuncAnimation
import matplotlib.pyplot as plt


os.system("cls")

PATH = r"C:\Users\varun\Desktop\flight_software\telemetry_store.jsonl"

def get_packets():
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

#graphing animation code

def graph_drawing(generator):
    # initial data
    timeaxis = [0]
    distance = [0]
    velocity = [0]

    # creating the first plot and frame
    fig, ax = plt.subplots(1,2,sharex=True)
    ax[0].set_title("Altitude vs Time")
    ax[1].yaxis.set_label_position("right")
    ax[1].set_title("Velocity vs Time")
    ax[0].set_ylabel("Altitude (m)")
    ax[1].set_ylabel("Velocity (m/s)")
    fig.supxlabel("Time (s)")
    graph_alti = ax[0].plot(timeaxis,distance,color = 'g')[0]
    graph_vel = ax[1].plot(timeaxis,velocity,color = 'r')[0]
    ax[1].axhline(0,color='black',linestyle='--',linewidth=1)
    graph_alti.set_picker(5)
    graph_vel.set_picker(5)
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
            
        except StopIteration as e:
            print("generator closed")
            anim.event_source.stop()
    anim = FuncAnimation(fig, update, frames = None,interval=500)  
    phases = detect_flight_phases(packets)
    for axisselect in ax:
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
        axisselect.legend()
    return fig,ax,anim,graph_alti,graph_vel
packets = list(time_defined_log_run(35))
fig,ax,anim,grapha,graphv = graph_drawing(packets)

def enable_interaction(fig,ax,packets,grapha,graphv):
    ann = None
    def pick_event(event):
        nonlocal ann
        if event.inaxes and grapha.contains(event)[0]:
            timex = event.xdata
            closest_time_packet = min(packets,key=lambda p:abs(p["time"]-timex))
            if ann:
                ann.remove()
            ann = ax[0].annotate(("\n".join(f"{keys}={values}" for keys,values in closest_time_packet.items())),xy=(timex,event.ydata),arrowprops=dict(facecolor='black', shrink=0.05))
            fig.canvas.draw()
        if event.inaxes and graphv.contains(event)[0]:
            timex = event.xdata
            closest_time_packet = min(packets,key=lambda p:abs(p["time"]-timex))
            if ann:
                ann.remove()
            ann = ax[1].annotate(("\n".join(f"{keys}={values}" for keys,values in closest_time_packet.items())),xy=(timex,event.ydata),arrowprops=dict(facecolor='black', shrink=0.05))
            fig.canvas.draw()
        if not event.inaxes:
            try:
                ann.remove()
                ann = None
                fig.canvas.draw_idle()
            except AttributeError:
                fig.canvas.draw_idle()
    fig.canvas.mpl_connect("motion_notify_event",pick_event)


#graph_drawing(time_defined_log_run(35))
enable_interaction(fig,ax,packets,grapha,graphv)
plt.show()