# ==============================================================================
# run.do - Automated ModelSim Compile & Simulation Script
# Compatible with ModelSim Intel FPGA Starter Edition 10.5b and 2020.1
#
# Usage (Batch):  vsim -c -do "do run.do; quit -f"
# Usage (GUI):    do run.do
# ==============================================================================

# Auto-resolve project root directory safely in both ModelSim `do` and `source`
# (Note: ModelSim's `do` sets [info script] to C:/mtitcl/vsim/vsim, not the .do path)
if {[file exists [info script]] && [string match "*.do" [info script]]} {
    set SCRIPT_DIR [file dirname [file normalize [info script]]]
} elseif {[file exists "project/single_cycle_arm_ch7.sv"]} {
    set SCRIPT_DIR [pwd]
} elseif {[file exists "../project/single_cycle_arm_ch7.sv"]} {
    set SCRIPT_DIR [file dirname [pwd]]
} else {
    set SCRIPT_DIR [pwd]
}
cd $SCRIPT_DIR

# Ensure output directories exist
file mkdir "testbench/results"
file mkdir "testbench/results/waveforms"

# Record full compile + simulation transcript
transcript file "$SCRIPT_DIR/testbench/results/simulation_transcript.txt"

# Clean and recreate work library
if {[file exists work]} {
    vdel -lib work -all
}
vlib work

# Compile RTL modules
vlog -sv -work work \
    project/single_cycle_arm_ch7.sv \
    project/imem.sv \
    project/dmem.sv \
    project/top.sv

# Compile verification testbenches
vlog -sv -work work \
    testbench/testbench_arm_control.sv \
    testbench/driver.sv \
    testbench/monitor.sv \
    testbench/reference_model.sv \
    testbench/scoreboard.sv \
    testbench/coverage.sv \
    testbench/tb_top.sv

# ------------------------------------------------------------------------------
# Step 1: Run Unit & Textbook Control Testbench (testbench_arm_control)
# Runs inside project/ so imem's $readmemh("memfile.dat", RAM) resolves locally.
# ------------------------------------------------------------------------------
cd "$SCRIPT_DIR/project"
vsim -voptargs=+acc -L ../work ../work.testbench_arm_control +AUTO_FINISH -wlf ../testbench/results/waveforms/control_unit.wlf
onbreak {resume}
onfinish stop
log -r /*
run -all
quit -sim
cd $SCRIPT_DIR

# ------------------------------------------------------------------------------
# Step 2: Run Full Self-Checking Verification Environment (tb_top)
# ------------------------------------------------------------------------------
vsim -voptargs=+acc -lib work work.tb_top -wlf testbench/results/waveforms/vsim.wlf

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

    add wave -noupdate -divider "Register Write"
    add wave -noupdate -group "RegWrite" /tb_top/dut/arm/ctrl/RegWrite
    add wave -noupdate -group "RegWrite" -radix unsigned /tb_top/dut/Instr(15:12)
    add wave -noupdate -group "RegWrite" -radix hexadecimal /tb_top/dut/arm/dp/Result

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
