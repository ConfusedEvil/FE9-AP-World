// Decompile functions at addresses and list references to each address.
// @category FE9

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class DecompileAddresses extends GhidraScript {
    @Override
    protected void run() throws Exception {
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (String argument : getScriptArgs()) {
            Address address = toAddr(argument.replace("0x", ""));
            println("ADDRESS " + address);
            ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(address);
            while (refs.hasNext()) {
                Reference ref = refs.next();
                println("REF " + ref.getFromAddress() + " " + ref.getReferenceType());
            }
            Function function = getFunctionAt(address);
            if (function == null) {
                function = getFunctionContaining(address);
            }
            if (function == null) {
                println("NO_FUNCTION");
                continue;
            }
            println("FUNCTION " + function.getName() + " " + function.getEntryPoint());
            DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
            if (result.decompileCompleted()) {
                println(result.getDecompiledFunction().getC());
            } else {
                println("DECOMPILE_ERROR " + result.getErrorMessage());
            }
        }
        decompiler.dispose();
    }
}
