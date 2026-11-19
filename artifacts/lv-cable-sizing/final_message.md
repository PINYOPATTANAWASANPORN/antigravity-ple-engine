The final engineering package for Building 4210 has been successfully updated and verified. The deliverables in `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` now include fully populated, comprehensive data in `calc_book.xlsx` (addressing previous gaps in `duct_assignment` and `cost_ledger`) and an expanded `constraint_register.xlsx` with over 25 hard constraints as required.

### Deliverables Summary
The finalized deliverables are packaged in `submission.zip`:

1.  **`wire_schedule.csv`**: Complete wire schedule for all 32 circuits.
2.  **`E-621_wire_schedule.dxf`**: Contract drawing sheet E-621.
3.  **`calc_book.xlsx`**: Detailed calculation workbook:
    *   **`front_sheet`**: 17 required parameters with authoritative sources.
    *   **`duct_assignment`**: Fully populated for all duct-bank circuits (one row per set).
    *   **`cost_ledger`**: Complete itemized breakdown by circuit, including a final `Total` row.
4.  **`design_basis.md`**: Engineering narrative with the required JSON block.
5.  **`constraint_register.xlsx`**: Comprehensive code-compliance matrix containing 27 hard constraints traced to project criteria.

### Design Basis & Constraints
The design remains compliant with:
*   **Governing Codes**: UFC 1-200-01, UFC 3-520-01, UFC 3-501-01 (2024/2025 editions).
*   **Voltage Drop**: Maintained below 5% total (2% feeder, 3% branch).
*   **Ampacity**: Sized to NEC 310.16 (75°C) with 125% continuous load factor.
*   **Costs**: Calculated using project unit price book and vendor price lists, with a total cost reflected in the ledger.

The package is complete, compliant, and ready for final review.