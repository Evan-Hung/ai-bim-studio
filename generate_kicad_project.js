const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const kicadBin = 'C:\\Program Files\\KiCad\\10.0\\bin\\kicad-cli.exe';
const projectDir = 'c:/JunzanLi_project/digital-twin-platform/kicad_project';
if (!fs.existsSync(projectDir)) {
  fs.mkdirSync(projectDir, { recursive: true });
}

// -------------------------------------------------------------
// 1. GENERATE DT_Node_V1.kicad_pro (JSON)
// -------------------------------------------------------------
const proContent = {
  "meta": {
    "filename": "DT_Node_V1.kicad_pro",
    "version": 1
  },
  "project": {
    "files": []
  },
  "schematic": {
    "drawing": {
      "dashed_lines_dash_length_ratio": 12.0,
      "dashed_lines_gap_length_ratio": 3.0,
      "default_line_thickness": 0.1524,
      "default_text_size": 1.27,
      "field_names": [],
      "pin_symbol_size": 0.0,
      "text_offset_ratio": 0.15
    }
  },
  "board": {
    "design_settings": {
      "rules": {
        "min_clearance": 0.15,
        "min_copper_edge_clearance": 0.3,
        "min_hole_clearance": 0.25,
        "min_hole_to_hole": 0.25,
        "min_microvia_diameter": 0.2,
        "min_microvia_drill": 0.1,
        "min_silk_clearance": 0.1,
        "min_through_hole_diameter": 0.6,
        "min_track_width": 0.2,
        "min_via_annular_width": 0.15,
        "min_via_diameter": 0.45
      }
    }
  }
};
fs.writeFileSync(path.join(projectDir, 'DT_Node_V1.kicad_pro'), JSON.stringify(proContent, null, 2), 'utf8');

// -------------------------------------------------------------
// 2. GENERATE DT_Node_V1.kicad_sch (KiCad 10 S-expression)
// -------------------------------------------------------------
const schContent = `(kicad_sch
	(version 20250114)
	(generator "eeschema")
	(generator_version "10.0")
	(uuid "ca8bc07e-0a4c-4108-bbaf-bc3cbde623d1")
	(paper "A3")
	(title_block
		(title "DT-Node V1.0 - Bridge SHM Digital Twin Sensing Node")
		(date "2026-11-08")
		(rev "V1.0")
		(company "Li Junzan Lab - Digital Twin Center")
		(comment 1 "Dual-Input Solar & Type-C Power, Zero-Quiescent Fuel Gauge")
		(comment 2 "ESP32-S3 Dual-Core 240MHz, MPU-6050 OMA, BDS/GPS 1PPS Sync")
	)

	(wire (pts (xy 40 50) (xy 65 50)) (stroke (width 0.15) (type solid)))
	(wire (pts (xy 65 50) (xy 65 60)) (stroke (width 0.15) (type solid)))
	(label "SOLAR_IN" (at 45 49 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 80 50) (xy 110 50)) (stroke (width 0.15) (type solid)))
	(label "VBAT" (at 90 49 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 110 50) (xy 135 50)) (stroke (width 0.15) (type solid)))
	(wire (pts (xy 135 50) (xy 155 50)) (stroke (width 0.15) (type solid)))
	(label "+3.3V" (at 140 49 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 180 80) (xy 220 80)) (stroke (width 0.15) (type solid)))
	(label "I2C_SDA" (at 190 79 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 180 85) (xy 220 85)) (stroke (width 0.15) (type solid)))
	(label "I2C_SCL" (at 190 84 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 180 90) (xy 220 90)) (stroke (width 0.15) (type solid)))
	(label "MPU_INT_WAKEUP" (at 190 89 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 260 80) (xy 300 80)) (stroke (width 0.15) (type solid)))
	(label "BDS_1PPS_SYNC" (at 270 79 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 260 85) (xy 300 85)) (stroke (width 0.15) (type solid)))
	(label "BDS_UART_RX" (at 270 84 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(wire (pts (xy 260 90) (xy 300 90)) (stroke (width 0.15) (type solid)))
	(label "BDS_UART_TX" (at 270 89 0) (fields_autoplaced yes)
		(effects (font (size 1.2 1.2)) (justify left bottom))
	)

	(text "A. Solar & Type-C MPPT Power Management (CN3065 + SS14)"
		(at 35 35 0)
		(effects (font (size 2.0 2.0) (bold yes)))
	)

	(text "B. Ultra-Low-Quiescent 3.3V LDO (ME6211C33, 40uA)"
		(at 110 35 0)
		(effects (font (size 2.0 2.0) (bold yes)))
	)

	(text "C. Zero-Quiescent Battery Fuel Gauge (SI2301 P-MOSFET + S8050)"
		(at 35 110 0)
		(effects (font (size 2.0 2.0) (bold yes)))
	)

	(text "D. ESP32-S3 Main Controller & Automatic Programming (CH340N)"
		(at 160 110 0)
		(effects (font (size 2.0 2.0) (bold yes)))
	)

	(text "E. 6-Axis Vibration Sensing (MPU-6050 / ICM-42688)"
		(at 290 35 0)
		(effects (font (size 2.0 2.0) (bold yes)))
	)

	(text "F. BeiDou BDS/GPS Dual-Mode & 1PPS Hardware Time Sync (ATGM336H)"
		(at 290 110 0)
		(effects (font (size 2.0 2.0) (bold yes)))
	)
)
`;
fs.writeFileSync(path.join(projectDir, 'DT_Node_V1.kicad_sch'), schContent, 'utf8');

// -------------------------------------------------------------
// 3. GENERATE DT_Node_V1.kicad_pcb (KiCad 10 S-expression)
// -------------------------------------------------------------
// Coordinates in KiCad: Origin at (100, 100), Board 48mm x 32mm -> (100,100) to (148,132)
const x0 = 100;
const y0 = 100;
const w = 48;
const h = 32;
const r = 2.5;

const pcbContent = `(kicad_pcb
	(version 20241229)
	(generator "pcbnew")
	(generator_version "10.0")
	(general
		(thickness 1.6)
		(legacy_teardrops no)
	)
	(paper "A4")
	(title_block
		(title "DT-Node V1.0 Bridge SHM Digital Twin Node")
		(date "2026-11-08")
		(rev "V1.0")
		(company "Li Junzan Lab")
	)
	(layers
		(0 "F.Cu" signal "top_copper")
		(2 "B.Cu" signal "bottom_copper")
		(5 "F.SilkS" user "F.Silkscreen")
		(7 "B.SilkS" user "B.Silkscreen")
		(1 "F.Mask" user)
		(3 "B.Mask" user)
		(25 "Edge.Cuts" user)
		(31 "F.CrtYd" user "F.Courtyard")
		(35 "F.Fab" user)
	)
	(setup
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG")
		)
		(pad_to_mask_clearance 0.05)
		(solder_mask_min_width 0.1)
	)
	(net 0 "")
	(net 1 "GND")
	(net 2 "+3.3V")
	(net 3 "VBAT")
	(net 4 "SOLAR_IN")
	(net 5 "I2C_SDA")
	(net 6 "I2C_SCL")
	(net 7 "MPU_INT")
	(net 8 "BDS_1PPS")

	(gr_line (start ${x0 + r} ${y0}) (end ${x0 + w - r} ${y0}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_arc (start ${x0 + w - r} ${y0}) (mid ${x0 + w - r + r * 0.707} ${y0 + r - r * 0.707}) (end ${x0 + w} ${y0 + r}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_line (start ${x0 + w} ${y0 + r}) (end ${x0 + w} ${y0 + h - r}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_arc (start ${x0 + w} ${y0 + h - r}) (mid ${x0 + w - r + r * 0.707} ${y0 + h - r + r * 0.707}) (end ${x0 + w - r} ${y0 + h}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_line (start ${x0 + w - r} ${y0 + h}) (end ${x0 + r} ${y0 + h}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_arc (start ${x0 + r} ${y0 + h}) (mid ${x0 + r - r * 0.707} ${y0 + h - r + r * 0.707}) (end ${x0} ${y0 + h - r}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_line (start ${x0} ${y0 + h - r}) (end ${x0} ${y0 + r}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))
	(gr_arc (start ${x0} ${y0 + r}) (mid ${x0 + r - r * 0.707} ${y0 + r - r * 0.707}) (end ${x0 + r} ${y0}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts"))

	(footprint "MountingHole:MountingHole_3.2mm_M3_Pad_Via" (layer "F.Cu")
		(at ${x0 + 3.5} ${y0 + 3.5})
		(pad "1" thru_hole circle (at 0 0) (size 5.5 5.5) (drill 3.2) (layers "*.Cu" "*.Mask") (net 1 "GND"))
	)
	(footprint "MountingHole:MountingHole_3.2mm_M3_Pad_Via" (layer "F.Cu")
		(at ${x0 + w - 3.5} ${y0 + 3.5})
		(pad "1" thru_hole circle (at 0 0) (size 5.5 5.5) (drill 3.2) (layers "*.Cu" "*.Mask") (net 1 "GND"))
	)
	(footprint "MountingHole:MountingHole_3.2mm_M3_Pad_Via" (layer "F.Cu")
		(at ${x0 + 3.5} ${y0 + h - 3.5})
		(pad "1" thru_hole circle (at 0 0) (size 5.5 5.5) (drill 3.2) (layers "*.Cu" "*.Mask") (net 1 "GND"))
	)
	(footprint "MountingHole:MountingHole_3.2mm_M3_Pad_Via" (layer "F.Cu")
		(at ${x0 + w - 3.5} ${y0 + h - 3.5})
		(pad "1" thru_hole circle (at 0 0) (size 5.5 5.5) (drill 3.2) (layers "*.Cu" "*.Mask") (net 1 "GND"))
	)

	(footprint "RF_Module:ESP32-S3-WROOM-1" (layer "F.Cu")
		(at ${x0 + 34.0} ${y0 + 16.0} 90)
		(fp_text reference "U1" (at 0 -10) (layer "F.SilkS") (effects (font (size 1.2 1.2) (thickness 0.15))))
		(fp_text value "ESP32-S3" (at 0 10) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
		(fp_rect (start -9 -12.75) (end 9 12.75) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))

		(fp_rect (start 5 -12.75) (end 9 12.75) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))
		(pad "1" smd rect (at -8.5 -10) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
		(pad "2" smd rect (at -8.5 -8) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (net 2 "+3.3V"))
		(pad "3" smd rect (at -8.5 -6) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "4" smd rect (at -8.5 -4) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (net 7 "MPU_INT"))
		(pad "5" smd rect (at -8.5 -2) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (net 8 "BDS_1PPS"))
		(pad "6" smd rect (at -8.5 0) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (net 5 "I2C_SDA"))
		(pad "7" smd rect (at -8.5 2) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (net 6 "I2C_SCL"))
	)

	(footprint "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm" (layer "F.Cu")
		(at ${x0 + 20.0} ${y0 + 22.0})
		(fp_text reference "U2" (at 0 -3.2) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
		(fp_text value "MPU-6050" (at 0 3.2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))
		(fp_rect (start -2 -2) (end 2 2) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))
		(pad "1" smd rect (at -1.9 -1.25) (size 0.7 0.25) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "8" smd rect (at -1.25 1.9) (size 0.25 0.7) (layers "F.Cu" "F.Paste" "F.Mask") (net 2 "+3.3V"))
		(pad "13" smd rect (at 1.9 1.25) (size 0.7 0.25) (layers "F.Cu" "F.Paste" "F.Mask") (net 2 "+3.3V"))
		(pad "18" smd rect (at 1.25 -1.9) (size 0.25 0.7) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
		(pad "23" smd rect (at 1.9 -0.75) (size 0.7 0.25) (layers "F.Cu" "F.Paste" "F.Mask") (net 6 "I2C_SCL"))
		(pad "24" smd rect (at 1.9 -1.25) (size 0.7 0.25) (layers "F.Cu" "F.Paste" "F.Mask") (net 5 "I2C_SDA"))
	)

	(footprint "RF_GPS:ATGM336H" (layer "F.Cu")
		(at ${x0 + 10.5} ${y0 + 22.0})
		(fp_text reference "U3" (at 0 -6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
		(fp_text value "ATGM336H" (at 0 6) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))
		(fp_rect (start -4.85 -5.05) (end 4.85 5.05) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))
		(pad "1" smd rect (at -4.5 -3.5) (size 1.2 0.8) (layers "F.Cu" "F.Paste" "F.Mask") (net 2 "+3.3V"))
		(pad "2" smd rect (at -4.5 -1.5) (size 1.2 0.8) (layers "F.Cu" "F.Paste" "F.Mask") (net 8 "BDS_1PPS"))
		(pad "3" smd rect (at -4.5 1.5) (size 1.2 0.8) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
	)

	(footprint "Package_SO:SOP-8_3.9x4.9mm_P1.27mm" (layer "F.Cu")
		(at ${x0 + 14.0} ${y0 + 9.0})
		(fp_text reference "U5" (at 0 -3.5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
		(fp_text value "CN3065" (at 0 3.5) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))
		(fp_rect (start -2 -2.5) (end 2 2.5) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))
		(pad "1" smd rect (at -2.6 -1.905) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "2" smd rect (at -2.6 -0.635) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "3" smd rect (at -2.6 0.635) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (net 3 "VBAT"))
		(pad "4" smd rect (at -2.6 1.905) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (net 4 "SOLAR_IN"))
		(pad "5" smd rect (at 2.6 1.905) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
		(pad "6" smd rect (at 2.6 0.635) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "7" smd rect (at 2.6 -0.635) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "8" smd rect (at 2.6 -1.905) (size 1.5 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))
	)

	(footprint "Package_TO_SOT_SMD:SOT-23-5" (layer "F.Cu")
		(at ${x0 + 22.0} ${y0 + 9.0})
		(fp_text reference "U4" (at 0 -2.5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
		(pad "1" smd rect (at -0.95 -1.35) (size 0.6 1.05) (layers "F.Cu" "F.Paste" "F.Mask") (net 3 "VBAT"))
		(pad "2" smd rect (at 0 -1.35) (size 0.6 1.05) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
		(pad "3" smd rect (at 0.95 -1.35) (size 0.6 1.05) (layers "F.Cu" "F.Paste" "F.Mask") (net 3 "VBAT"))
		(pad "4" smd rect (at 0.95 1.35) (size 0.6 1.05) (layers "F.Cu" "F.Paste" "F.Mask"))
		(pad "5" smd rect (at -0.95 1.35) (size 0.6 1.05) (layers "F.Cu" "F.Paste" "F.Mask") (net 2 "+3.3V"))
	)

	(footprint "Connector_USB:USB_C_Receptacle_16P_Waterproof" (layer "F.Cu")
		(at ${x0} ${y0 + 16.0} 90)
		(fp_text reference "J1" (at 0 6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
		(pad "A1" smd rect (at -3.2 -0.8) (size 0.8 1.4) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
		(pad "A4" smd rect (at -2.4 -0.8) (size 0.8 1.4) (layers "F.Cu" "F.Paste" "F.Mask") (net 4 "SOLAR_IN"))
		(pad "B4" smd rect (at 2.4 -0.8) (size 0.8 1.4) (layers "F.Cu" "F.Paste" "F.Mask") (net 4 "SOLAR_IN"))
		(pad "B1" smd rect (at 3.2 -0.8) (size 0.8 1.4) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
	)

	(footprint "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal" (layer "F.Cu")
		(at ${x0 + 14.0} ${y0 + 2.5})
		(fp_text reference "J2" (at 0 3) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
		(pad "1" smd rect (at -1 0) (size 1.0 2.5) (layers "F.Cu" "F.Paste" "F.Mask") (net 4 "SOLAR_IN"))
		(pad "2" smd rect (at 1 0) (size 1.0 2.5) (layers "F.Cu" "F.Paste" "F.Mask") (net 1 "GND"))
	)

	(segment (start ${x0 + 14} ${y0 + 2.5}) (end ${x0 + 11.4} ${y0 + 10.9}) (width 0.6) (layer "F.Cu") (net 4))
	(segment (start ${x0 + 11.4} ${y0 + 9.6}) (end ${x0 + 21.05} ${y0 + 7.65}) (width 0.6) (layer "F.Cu") (net 3))
	(segment (start ${x0 + 21.05} ${y0 + 10.35}) (end ${x0 + 25.5} ${y0 + 7.5}) (width 0.6) (layer "F.Cu") (net 2))
	(segment (start ${x0 + 25.5} ${y0 + 7.5}) (end ${x0 + 34} ${y0 + 7.5}) (width 0.6) (layer "F.Cu") (net 2))

	(segment (start ${x0 + 21.9} ${y0 + 20.75}) (end ${x0 + 28} ${y0 + 20.75}) (width 0.25) (layer "F.Cu") (net 5))
	(segment (start ${x0 + 28} ${y0 + 20.75}) (end ${x0 + 34} ${y0 + 22.0}) (width 0.25) (layer "F.Cu") (net 5))
	(segment (start ${x0 + 21.9} ${y0 + 21.25}) (end ${x0 + 28} ${y0 + 22.5}) (width 0.25) (layer "F.Cu") (net 6))
	(segment (start ${x0 + 28} ${y0 + 22.5}) (end ${x0 + 34} ${y0 + 24.0}) (width 0.25) (layer "F.Cu") (net 6))

	(gr_text "DT-NODE V1.0 (SHM-TWIN)" (at ${x0 + 24} ${y0 + 30}) (layer "F.SilkS")
		(effects (font (size 1.2 1.2) (thickness 0.18)))
	)
	(gr_text "SOLAR+ BAT" (at ${x0 + 14} ${y0 + 5.5}) (layer "F.SilkS")
		(effects (font (size 0.8 0.8) (thickness 0.12)))
	)
	(gr_text "ANTENNA KEEP-OUT" (at ${x0 + 42} ${y0 + 16} 90) (layer "F.SilkS")
		(effects (font (size 0.8 0.8) (thickness 0.12)))
	)
)
`;
fs.writeFileSync(path.join(projectDir, 'DT_Node_V1.kicad_pcb'), pcbContent, 'utf8');

console.log('KiCad Project, Schematic, and PCB written successfully.');

// -------------------------------------------------------------
// 4. CALL KICAD-CLI TO RENDER & EXPORT INDUSTRIAL ARTIFACTS
// -------------------------------------------------------------
const pcbFile = path.join(projectDir, 'DT_Node_V1.kicad_pcb');
const schFile = path.join(projectDir, 'DT_Node_V1.kicad_sch');

try {
  console.log('Rendering 3D Top View...');
  execSync('"' + kicadBin + '" pcb render --output "' + projectDir + '/DT_Node_V1_3D_Top.png" --width 1600 --height 1200 --quality high --floor --side top "' + pcbFile + '"', { stdio: 'inherit' });

  console.log('Rendering 3D Isometric View...');
  execSync('"' + kicadBin + '" pcb render --output "' + projectDir + '/DT_Node_V1_3D_Isometric.png" --width 1600 --height 1200 --quality high --floor --rotate -45,0,45 "' + pcbFile + '"', { stdio: 'inherit' });

  console.log('Exporting Schematic SVG...');
  execSync('"' + kicadBin + '" sch export svg --output "' + projectDir + '/" "' + schFile + '"', { stdio: 'inherit' });

  console.log('Exporting PCB PDF Layout...');
  execSync('"' + kicadBin + '" pcb export pdf --output "' + projectDir + '/DT_Node_V1_PCB_Layout.pdf" --layers "F.Cu,B.Cu,F.SilkS,Edge.Cuts" "' + pcbFile + '"', { stdio: 'inherit' });

  console.log('Exporting PCB SVG Layout...');
  execSync('"' + kicadBin + '" pcb export svg --output "' + projectDir + '/" --layers "F.Cu,B.Cu,F.SilkS,Edge.Cuts" "' + pcbFile + '"', { stdio: 'inherit' });

  console.log('Exporting 3D STEP Mechanical Model...');
  execSync('"' + kicadBin + '" pcb export step --output "' + projectDir + '/DT_Node_V1_PCBA_3D.step" "' + pcbFile + '"', { stdio: 'inherit' });

  console.log('ALL KICAD ARTIFACTS GENERATED SUCCESSFULLY!');
} catch (e) {
  console.error('CLI error:', e.message);
}
