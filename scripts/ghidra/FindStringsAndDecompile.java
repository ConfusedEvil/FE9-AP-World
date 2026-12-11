// Locate requested strings, their references, and decompile referencing functions.
// @category FE9

import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

public class FindStringsAndDecompile extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] queries = getScriptArgs();
        if (queries.length == 0) {
            queries = new String[] {"Convoy(%d)", "WSHOP_ITEMS_Cxx", "shop/shopitem_n.bin"};
        }
        Memory memory = currentProgram.getMemory();
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        Set<Address> emittedFunctions = new HashSet<>();
        for (String query : queries) {
            byte[] needle = query.getBytes(StandardCharsets.US_ASCII);
            println("QUERY " + query);
            Address found = memory.findBytes(currentProgram.getMinAddress(), needle, null, true, monitor);
            while (found != null) {
                println("STRING " + found);
                ReferenceIterator refs = currentProgram.getReferenceManager().getReferencesTo(found);
                while (refs.hasNext()) {
                    Reference ref = refs.next();
                    Address from = ref.getFromAddress();
                    println("REF " + from);
                    Function function = getFunctionContaining(from);
                    if (function != null && emittedFunctions.add(function.getEntryPoint())) {
                        println("FUNCTION " + function.getName() + " " + function.getEntryPoint());
                        DecompileResults result = decompiler.decompileFunction(function, 60, monitor);
                        if (result.decompileCompleted()) {
                            println(result.getDecompiledFunction().getC());
                        } else {
                            println("DECOMPILE_ERROR " + result.getErrorMessage());
                        }
                    }
                }
                Address next = found.add(1);
                found = next.compareTo(currentProgram.getMaxAddress()) <= 0
                    ? memory.findBytes(next, needle, null, true, monitor)
                    : null;
            }
        }
        decompiler.dispose();
    }
}
