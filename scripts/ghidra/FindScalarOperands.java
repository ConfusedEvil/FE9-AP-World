// Find instructions using scalar operands in an inclusive range, then decompile their functions.
// @category FE9

import java.util.LinkedHashSet;
import java.util.Set;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.scalar.Scalar;

public class FindScalarOperands extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        long first = Long.decode(args.length > 0 ? args[0] : "0x1b3");
        long last = Long.decode(args.length > 1 ? args[1] : "0x1bb");
        Set<Function> functions = new LinkedHashSet<>();
        InstructionIterator instructions = currentProgram.getListing().getInstructions(true);
        while (instructions.hasNext()) {
            Instruction instruction = instructions.next();
            boolean match = false;
            for (int operand = 0; operand < instruction.getNumOperands(); operand++) {
                for (Object object : instruction.getOpObjects(operand)) {
                    if (object instanceof Scalar) {
                        long value = ((Scalar)object).getUnsignedValue();
                        if (value >= first && value <= last) {
                            match = true;
                        }
                    }
                }
            }
            if (match) {
                println("MATCH " + instruction.getAddress() + " " + instruction);
                Function function = getFunctionContaining(instruction.getAddress());
                if (function != null) {
                    functions.add(function);
                }
            }
        }

        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (Function function : functions) {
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
