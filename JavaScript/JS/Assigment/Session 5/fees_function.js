// Que-1


function calcNetFees(month,monthlyFees,discountPer) {
    let calFees=month*monthlyFees
    let totalDis=(calFees*discountPer)/100
    let totalFees=calFees-totalDis
    
    return totalFees
    
}
console.log("Total Fees:-",calcNetFees(3,2200,0));


// Que-2



const lateFees=function(days) {
    let calcLateFees=0;

    if(days<=5){
        calcLateFees=50*days
    }else{
        calcLateFees=(50*5)+((days-5)*100)
    }
    return calcLateFees
}
console.log("Late fees Charges Are ",lateFees(5));
console.log("Late fees Charges Are ",lateFees(8));


// Que-3

const formatRupees=amount =>"₹"+ amount.toLocaleString("en-IN")

console.log(formatRupees(950));
console.log(formatRupees(9720));
console.log(formatRupees(125000));


// Que-4


const buildReceipt=function(name,months,monthlyFee,discountPercent,lateDays) {
    let feesDetail=calcNetFees(months,monthlyFee,discountPercent)
    let lateFeesDetail=lateFees(lateDays)

    let total=feesDetail+lateFeesDetail

    return name + " | Fee " + formatRupees(feesDetail) +
        " | Late " + formatRupees(lateFeesDetail) +
        " | Total " + formatRupees(total)
};

console.log(buildReceipt("Aarav", 6, 1800, 10, 3));