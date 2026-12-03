# Clock constraint: 10 ns period (100 MHz) matching testbench clock
create_clock -name clk -period 10.000 [get_ports {clk}]
derive_clock_uncertainty
