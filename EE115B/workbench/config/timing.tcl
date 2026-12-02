# OpenSTA driver. Fail explicitly: some versions return success after Tcl errors.
if {[catch {
    read_liberty $::env(STA_LIBRARY)
    read_verilog $::env(STA_NETLIST)
    link_design $::env(STA_TOP)
    read_sdc $::env(STA_CONSTRAINTS)
    check_setup -verbose
    report_checks -path_delay max -group_count 1 -endpoint_count 1 -sort_by_slack -format full -fields {net} -digits 9
    report_worst_slack -digits 9
    set slack [sta::worst_slack -max]
    puts "STA_PERIOD_NS [expr {100.0 - $slack}]"
    puts "STA_COMPLETE"
} message]} {
    puts stderr "ERROR: $message"
    exit 1
}
exit 0
