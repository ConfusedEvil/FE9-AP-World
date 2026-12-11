package random.general;

import util.DebugPrinter;
import util.recordkeeper.RecordKeeper;
import util.recordkeeper.fe9.ChangelogBuilder;

public abstract class Randomizer extends Thread {

	private RandomizerListener listener = null;
	
	public void setListener(RandomizerListener listener) {
		this.listener = listener;
	}
	
	protected void updateStatusString(String string) {
		DebugPrinter.log(DebugPrinter.Key.MAIN, string);
		if (listener != null) {
			listener.onStatusUpdate(string);
		}
	}
	
	protected void updateProgress(double progress) {
		if (listener != null) {
			listener.onProgressUpdate(progress);
		}
	}
	
	protected void notifyError(String errorString) {
		DebugPrinter.log(DebugPrinter.Key.MAIN, errorString);
		if (listener != null) {
			listener.onError(errorString);
		}
	}
	
	protected void notifyCompletion(RecordKeeper rk, ChangelogBuilder cb) {
		if (listener != null) {
			listener.onComplete(rk, cb);
		}
	}
}
