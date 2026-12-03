# ==============================================================================
# run_modelsim.do - ModelSim Verification Script inside Quartus Project Folder
# Usage (Batch):  vsim -c -do "do run_modelsim.do; quit -f"
# Usage (GUI):    do run_modelsim.do
# ==============================================================================

if {[file exists [info script]] && [string match "*.do" [info script]]} {
    set SCRIPT_DIR [file dirname [file normalize [info script]]]
} elseif {[file exists "rtl/single_cycle_arm_ch7.sv"]} {
    set SCRIPT_DIR [pwd]
} else {
    set SCRIPT_DIR [pwd]
}
cd $SCRIPT_DIR

file mkdir "sim_results"
file mkdir "sim_results/waveforms"

transcript file "$SCRIPT_DIR/sim_results/simulation_transcript.txt"

if {[file exists work]} {
    vdel -lib work -all
}
vlib work

# Compile RTL
vlog -sv -work work \
    rtl/single_cycle_arm_ch7.sv \
    rtl/imem.sv \
    rtl/dmem.sv \
    rtl/top.sv

# Compile Testbenches
vlog -sv -work work \
    tb/testbench_arm_control.sv \
    tb/driver.sv \
    tb/monitor.sv \
    tb/reference_model.sv \
    tb/scoreboard.sv \
    tb/coverage.sv \
    tb/tb_top.sv

# Step 1: Run testbench_arm_control (reads memfile.dat in $SCRIPT_DIR)
vsim -voptargs=+acc -lib work work.testbench_arm_control +AUTO_FINISH -wlf sim_results/waveforms/control_unit.wlf
onbreak {resume}
onfinish stop
log -r /*
run -all
quit -sim

# Step 2: Run tb_top (7 suites + RefModel + Scoreboard + Coverage)
vsim -voptargs=+acc -lib work work.tb_top -wlf sim_results/waveforms/vsim.wlf

if {![batch_mode]} {
    add wave -noupdate -divider "Clock / Reset"
    add wave -noupdate -group "Clock_Reset" /tb_top/clk /tb_top/reset

    add wave -noupdate -divider "PC / Instruction"
    add wave -noupdate -group "PC_Instr" -radix hexadecimal /tb_top/dut/PC /tb_top/dut/Instr

    add wave -noupdate -divider "Control Unit"
    add wave -noupdate -group "Control" /tb_top/dut/arm/ctrl/RegWrite /tb_top/dut/arm/ctrl/PCSrc /tb_top/dut/arm/ctrl/MemtoReg /tb_top/dut/arm/ctrl/ALUSrc /tb_top/dut/arm/ctrl/ALUControl /tb_top/dut/arm/ctrl/cl/CondEx /tb_top/dut/arm/ctrl/cl/Flags

    add wave -noupdate -divider "ALU / Datapath"
    add wave -noupdate -group "ALU" -radix hexadecimal /tb_top/dut/arm/dp/SrcA /tb_top/dut/arm/dp/SrcB /tb_top/dut/arm/dp/ALUResult /tb_top/dut/arm/dp/Result
    add wave -noupdate -group "ALU" -radix binary /tb_top/dut/arm/dp/ALUFlags

    add wave -noupdate -divider "Data Memory"
    add wave -noupdate -group "Memory" /tb_top/MemWrite
    add wave -noupdate -group "Memory" -radix hexadecimal /tb_top/DataAdr /tb_top/WriteData /tb_top/dut/ReadData

    configure wave -signalnamewidth 1
}

onbreak {resume}
onfinish stop
log -r /*
run -all

if {[batch_mode]} {
    quit -sim
}
