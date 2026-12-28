set script_dir [file dirname [file normalize [info script]]]
set proj_root  [file normalize "$script_dir/../../.."]
set b00_spec   "$proj_root/blocks/00_evt3_decoder/01_spec"
set b00_src    "$proj_root/blocks/00_evt3_decoder/03_hls/src"
set b01_spec   "$proj_root/blocks/01_async_to_sync/01_spec"
set b01b_src   "$proj_root/blocks/01b_async_to_sync_stream/03_hls/src"
set vec_dir    "$script_dir/test_vectors"

open_project prj_e2e_chain
set_top async_to_sync_stream
add_files "$b00_src/evt3_decoder.cpp" -cflags "-I$b00_spec"
add_files "$b01b_src/async_to_sync_stream.cpp" -cflags "-I$b01_spec"
add_files -tb "$script_dir/tb_e2e_chain.cpp" -cflags "-I$b00_spec -I$b00_src -I$b01_spec -I$b01b_src"

open_solution "sol_e2e" -flow_target vivado
set_part {xczu3eg-sbva484-1-e}
create_clock -period 10.0 -name default

csim_design -clean -argv "$vec_dir"
exit
