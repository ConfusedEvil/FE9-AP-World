// Print big-endian words at requested addresses.
// @category FE9

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;

public class ReadMemory extends GhidraScript {
    @Override
    protected void run() throws Exception {
        for (String argument : getScriptArgs()) {
            Address address = toAddr(argument.replace("0x", ""));
            println("ADDRESS " + address);
            for (int offset = 0; offset < 0x20; offset += 4) {
                Address current = address.add(offset);
                println(current + " " + String.format("%08X", getInt(current)));
            }
        }
    }
}
