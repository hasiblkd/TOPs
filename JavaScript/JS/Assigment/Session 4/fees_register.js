//Que-1


var fees=[1800, 2200, 1500, 2500, 1800, 3000, 1200, 2000]
let totalFees=0
for (let i = 0; i < fees.length; i++) {
    console.log("Student "+(i+1)+" :- ₹"+fees[i]);
}

for (let i = 0; i < fees.length; i++) {
    totalFees+=fees[i]
}
console.log("Total Fees:- ₹"+totalFees)



//Que-2


while (totalFees>0) {
    totalFees=Math.max(totalFees-3000,0)
    console.log("Remaining Installment Amount ₹"+totalFees);
    
    
}


//Que-3


let attempt=1
let paymentSuccess=7


do {
    if(attempt===paymentSuccess){
        console.log("Attment="+attempt,": Paid");  
    }else{
        console.log("Attment=",attempt,": Unpaid");  
    }
    attempt++
} while (attempt<=10 && attempt-1 !=paymentSuccess);




//Que-4



for (const fee of fees) {
    if (fee<1500){
        continue
    }else{
        console.log("Fees:-",fee);
    }
    
}




fees.forEach(fee => {
    if (fee<1500){
        return
    }else{
        console.log("fees",fee);
    } 
});
